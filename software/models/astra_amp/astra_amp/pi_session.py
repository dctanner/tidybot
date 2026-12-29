"""MuJoCo host adapter for the standalone TidyBot Pi agent harness."""

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from base64 import b64encode
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

from .kinematics import jaws
from .provider import FIELDS, MODEL, TOOLS
from .subscription import DESCRIPTIONS, INSTRUCTIONS

ROBOT = Path(__file__).resolve().parents[3] / "robot"


class PiSession:
    model = MODEL

    def __init__(self, smoke, budget=None, exchange=None):
        if (exchange is None) == (budget is None):
            raise ValueError("choose one explicit Pi provider")
        self.smoke = smoke
        self.brief = INSTRUCTIONS
        if smoke:
            self.brief = (
                "TidyBot simulation smoke test. No movement. Call inspect_view with view wrist; "
                "after the result call report_complete describing both images. Exactly one tool per turn."
            )
        self.transport = "pi-roam" if exchange else "pi-openai"
        self.exchange = exchange
        self.budget = budget
        self.tokens = []
        self.pending = None
        self.seen = set()
        self.proc = None
        self.stopped = threading.Event()
        self.temp = None
        self.created_exchange = False
        self.node = shutil.which("node")
        if not self.node or not (ROBOT / "node_modules/@earendil-works/pi-coding-agent").is_dir():
            raise ValueError("install Node and run npm ci --ignore-scripts in software/robot")
        if budget and not os.getenv("OPENAI_API_KEY"):
            raise ValueError("missing OPENAI_API_KEY")
        if budget and not os.environ["OPENAI_API_KEY"].startswith("sk-"):
            raise ValueError("pi requires an OpenAI API key with output-limit support")

    def close(self):
        self.stopped.set()
        if self.proc:
            self.proc.kill()
            self.proc.wait(timeout=3)
            self.proc.stdin.close()
            self.proc.stdout.close()
        if self.temp:
            self.temp.cleanup()
        if self.created_exchange and self.exchange.exists():
            shutil.rmtree(self.exchange)

    def relay(self, request, until):
        # Only the Roam agent reads this per-run private directory. Credentials and
        # provider headers never travel to the simulator. Rename publishes atomically.
        number = len(self.seen) + 1
        target = self.exchange / str(number)
        temp = self.exchange / "publishing"
        temp.mkdir()
        encoded = json.dumps(request, separators=(",", ":"))
        if len(encoded) > 4000000:
            raise RuntimeError("provider_pi_request_too_large")
        for i, start in enumerate(range(0, len(encoded), 40000)):
            (temp / f"{i}.part").write_text(encoded[start : start + 40000])
        temp.rename(target)
        reply = target / "reply.json"
        while not reply.is_file():
            if self.stopped.wait(0.04) or time.monotonic() >= until:
                raise RuntimeError("provider_pi_relay_timeout")
        if reply.stat().st_size > 256000:
            raise RuntimeError("provider_pi_invalid_reply")
        answer = json.loads(reply.read_text())
        shutil.rmtree(target)
        return answer

    def ask(self, snapshot, history, remaining):
        until = time.monotonic() + remaining
        state = {
            "q": snapshot.q,
            "jaws": jaws(snapshot.q),
            "target_id": 1,
            "dock_xy": snapshot.dock,
            "odom": snapshot.odom,
            "objects": list(map(asdict, snapshot.objects)),
            "remaining_s": remaining,
            "turns_left": 12 - len(history),
        }
        frame = {
            "state": state,
            "images": [b64encode(i).decode() for i in (snapshot.front, snapshot.wrist)],
            "result": history[-1] if history else None,
        }
        if not self.proc:
            if self.exchange:
                self.exchange.mkdir(mode=0o700)
                self.created_exchange = True
            self.temp = tempfile.TemporaryDirectory(prefix="tidybot-pi-")
            env = {"HOME": self.temp.name}
            if self.budget:
                env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
            frame.update(
                brief=self.brief,
                model=MODEL,
                roam=bool(self.exchange),
                tools=[
                    {
                        "name": t["name"],
                        "description": DESCRIPTIONS[t["name"]],
                        "parameters": t["parameters"],
                    }
                    for t in TOOLS
                    if not self.smoke or t["name"] in ("inspect_view", "report_complete")
                ],
                smoke=self.smoke,
            )
            self.proc = subprocess.Popen(
                [self.node, str(ROBOT / "simulation.mjs")],
                env=env,
                cwd=self.temp.name,
                text=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        if self.budget:
            reserved = self.budget.reserve()
        try:
            self.proc.stdin.write(json.dumps(frame, allow_nan=False) + "\n")
            self.proc.stdin.flush()
            reply = json.loads(self.proc.stdout.readline(4500000))
            if "inference" in reply and self.exchange:
                result = self.relay(reply["inference"], until)
                self.proc.stdin.write(json.dumps({"reply": result}) + "\n")
                self.proc.stdin.flush()
                reply = json.loads(self.proc.stdout.readline(256000))
            if "error" in reply:
                raise RuntimeError("provider_" + reply["error"])
            call = reply["call"]
            name, args, uid = call["name"], call["args"], call["id"]
            i, o = reply["usage"]
            if not all(type(n) is int and n >= 0 for n in (i, o)):
                raise ValueError("usage")
            if self.budget:
                self.budget.settle(reserved, SimpleNamespace(input_tokens=i, output_tokens=o))
            self.tokens.append([i, o])
            if (
                not isinstance(uid, str)
                or not uid
                or uid in self.seen
                or name not in FIELDS
                or not isinstance(args, dict)
                or set(args) != {FIELDS[name]}
                or not isinstance(args[FIELDS[name]], str)
            ):
                raise RuntimeError("provider_pi_tool_schema")
            if self.smoke and (
                (not history and (name, args) != ("inspect_view", {"view": "wrist"}))
                or (history and name != "report_complete")
            ):
                raise RuntimeError("provider_pi_smoke_sequence")
            self.pending = uid
            self.seen.add(uid)
            return name, args
        except (KeyError, TypeError, ValueError, OSError):
            raise RuntimeError("provider_pi_protocol") from None
