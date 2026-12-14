"""Opt-in ChatGPT session, never an API-key fallback. See subscription.mjs."""

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import sys
from base64 import b64encode
from dataclasses import asdict
from pathlib import Path

from .kinematics import jaws
from .provider import BRIEF, FIELDS, MODEL, TOOLS

BRIDGE = Path(__file__).with_suffix(".mjs")
DESCRIPTIONS = {
    "inspect_view": "Get a fresh image. view must be front or wrist.",
    "run_program": "Propose one segment; source is Python without Markdown fences.",
    "report_complete": "End the task with a brief explanation of the observed outcome.",
    "give_up": "Stop if the target cannot be handled.",
}
INSTRUCTIONS = (
    BRIEF
    + """
Calculate the target from measurements in your Python (scene.object or scene.points) rather than hard-coding image estimates. Do not print; stdout is a single typed proposal. Notebook entries must be JSON values.
Before closure both pads need 1.5 mm minimum clearance from the cube throughout the joint-space sweep (a straight vertical endpoint pair can bow several mm in x). Allow tracking tolerance. The cube's near face is the low x depth bound. Keep away from the floor even during withdrawal.
Use exactly one function call every turn. First image front, second wrist. Only tool results confirm execution. Rejected segments move nothing. No state survives between Python calls except notebook. Pose fields are numeric; joint q for plan.waypoint is four values, not the gripper. Keep the finger bottoms at least .0015 m off the floor. The 30 mm cube needs a commanded aperture below .026 m to count as closing; release requires at least .038 m, center z .015 to .020, and x within .009 of zone center. Jaw duration is max(.42, .85 * abs(angle change in radians)). Loaded pitch must stay within .05 of pi/2 and roll within .04 of zero. The jaw cannot end a segment low. You receive no scripted solution."""
)


def bridge(payload, remaining, *, action="request"):
    if remaining <= 0.1:
        raise RuntimeError("timeout")
    home = Path.home() / ".tidybot-subscription"
    try:
        if action == "login":
            home.mkdir(mode=0o700, exist_ok=True)
        directory = os.open(home, os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return {"error": "chatgpt_sign_in_required"}
    except OSError:
        return {"error": "unsafe_subscription_directory"}
    try:
        info = os.fstat(directory)
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            return {"error": "unsafe_subscription_directory"}
        # Serialize login and rotating refresh tokens across desktop processes.
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        node = shutil.which("node")
        if not node:
            return {"error": "subscription_node_required"}
        proc = subprocess.run(
            [str(Path(node).absolute()), str(BRIDGE), action],
            input=json.dumps(dict(payload, model=MODEL, timeout=int(remaining * 1000))),
            text=True,
            env={"HOME": str(home)},
            cwd=home,
            timeout=remaining,
            stdout=subprocess.PIPE,
            stderr=None if action == "login" else subprocess.DEVNULL,
            check=True,
        )
        return json.loads(proc.stdout)
    except BlockingIOError:
        return {"error": "subscription_busy"}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"error": "subscription_runtime_error"}
    finally:
        os.close(directory)


class Subscription:
    model = MODEL
    transport = "chatgpt-subscription"

    def __init__(self, smoke=False):
        self.smoke = smoke
        self.pending = None
        self.prior = []
        self.tokens = []
        self.brief = INSTRUCTIONS
        if smoke:
            self.brief = "No motion smoke test. Only call inspect_view with wrist, then after its result call report_complete describing the images. One function call per turn."

    def ask(self, snapshot, history, remaining):
        if self.pending:
            self.prior[-1]["result"] = history[-1]
        state = json.dumps(
            {
                "q": snapshot.q,
                "jaws": jaws(snapshot.q),
                "target_id": 1,
                "dock_xy": snapshot.dock,
                "odom": snapshot.odom,
                "objects": list(map(asdict, snapshot.objects)),
                "remaining_s": remaining,
                "turns_left": 12 - len(history),
            }
        )
        tools = [
            {
                "name": t["name"],
                "description": DESCRIPTIONS[t["name"]],
                "parameters": t["parameters"],
            }
            for t in TOOLS
        ]
        if self.smoke:
            expected = "report_complete" if self.pending else "inspect_view"
            tools = [t for t in tools if t["name"] == expected]
        response = bridge(
            {
                "brief": self.brief,
                "state": state,
                "prior": self.prior,
                "tools": tools,
                "images": [b64encode(img).decode() for img in (snapshot.front, snapshot.wrist)],
            },
            remaining,
        )
        if "usage" in response:
            self.tokens.append(response["usage"])
        if "error" in response:
            raise RuntimeError("provider_" + response["error"])
        call = response["call"]
        name, args = call["name"], call["arguments"]
        if (
            name not in {t["name"] for t in tools}
            or not isinstance(args, dict)
            or set(args) != {FIELDS[name]}
            or not isinstance(args[FIELDS[name]], str)
            or not call["id"]
            or any(p["call"]["id"] == call["id"] for p in self.prior)
        ):
            raise RuntimeError("provider_bad_or_repeated_call")
        self.pending = call["id"]
        self.prior.append({"state": state, "call": call, "usage": response["usage"]})
        return name, args


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TidyBot ChatGPT subscription setup")
    parser.add_argument("action", choices=["login", "check"])
    action = parser.parse_args().action
    if action == "login" and not sys.stderr.isatty():
        parser.error("Run login from a private, interactive terminal")
    response = bridge({}, 300 if action == "login" else 10, action=action)
    if not response.get("ready"):
        parser.error(response.get("error", "subscription_setup_failed"))
    print("ChatGPT OAuth configured locally. No model request sent.")
