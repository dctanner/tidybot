"""One-use isolated numerical worker. No shell, inherited credentials or pickle."""

import json
import math
import os
import select
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from .contracts import Proposal


def command():
    root = Path(__file__).parent.resolve()
    runtime = Path(sys.base_prefix)
    site = Path(sys.prefix) / "lib/python3.12/site-packages"
    args = [
        "/usr/bin/bwrap",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--setenv",
        "OPENBLAS_NUM_THREADS",
        "1",
        "--setenv",
        "LC_ALL",
        "C.UTF-8",
    ]

    def bind(src, dest):
        args.extend(["--ro-bind", str(src), dest])

    bind(runtime / "bin/python3.12", "/py/bin/python3.12")
    bind(runtime / "lib/python3.12", "/py/lib/python3.12")
    for name in ("numpy", "numpy.libs"):
        bind(site / name, "/numeric/" + name)
    for name in ("worker.py", "kinematics.py"):
        bind(root / name, "/api/" + name)
    for name in [
        "libc.so.6",
        "libm.so.6",
        "libpthread.so.0",
        "libdl.so.2",
        "libutil.so.1",
        "libseccomp.so.2",
        "libstdc++.so.6",
        "libgcc_s.so.1",
        "libz.so.1",
    ]:
        bind("/usr/lib/x86_64-linux-gnu/" + name, "/lib/x86_64-linux-gnu/" + name)
    bind("/lib64/ld-linux-x86-64.so.2", "/lib64/ld-linux-x86-64.so.2")
    return args + ["--remount-ro", "/", "--", "/py/bin/python3.12", "-ISB", "/api/worker.py"]


def invoke(payload, deadline, cancel):
    if len(payload) > 65536:
        raise ValueError("worker_input")
    with subprocess.Popen(
        command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={}
    ) as proc:
        out = bytearray()
        try:
            while True:
                if cancel.is_set():
                    raise RuntimeError("cancelled")
                if time.monotonic() >= deadline:
                    raise RuntimeError("worker_timeout")
                rd, wr, _ = select.select([proc.stdout], [proc.stdin] if payload else [], [], 0.01)
                if wr:
                    payload = payload[os.write(proc.stdin.fileno(), payload[:4096]) :]
                    if not payload:
                        proc.stdin.close()
                if rd:
                    buf = os.read(proc.stdout.fileno(), 4096)
                    if not buf:
                        break
                    out.extend(buf)
                    if len(out) > 8192:
                        raise ValueError("worker_output_limit")
            if proc.wait(timeout=max(0.001, deadline - time.monotonic())):
                raise ValueError("worker_failed")
        except BrokenPipeError as exc:
            raise ValueError("worker_failed") from exc
        finally:
            if proc.poll() is None:
                proc.kill()
    try:
        return json.loads(out)
    except (ValueError, RecursionError) as exc:
        raise ValueError("worker_malformed") from exc


def number(n):
    if type(n) not in (int, float) or abs(n) > 1000 or not math.isfinite(n):
        raise ValueError("nonfinite_or_type")
    return float(n)


def parse(raw, binding):
    if not isinstance(raw, dict) or set(raw) != {"steps", "end", "notebook"}:
        raise ValueError("schema")
    end, steps, notes = raw["end"], raw["steps"], raw["notebook"]
    if not isinstance(notes, dict) or len(json.dumps(notes, allow_nan=False)) > 1024:
        raise ValueError("notebook")
    if (
        not isinstance(end, list)
        or len(end) != 2
        or not isinstance(end[1], str)
        or len(end[1]) > 128
        or end[0] not in ("finish", "reobserve")
    ):
        raise ValueError("missing_end")
    if end[0] == "reobserve" and end[1] not in ("front", "wrist"):
        raise ValueError("view")
    if not isinstance(steps, list) or len(steps) > 8:
        raise ValueError("step_limit")
    result = []
    for step in steps:
        match step:
            case ["arm", [a, b, c, d], t]:
                result.append(("arm", tuple(map(number, (a, b, c, d))), number(t)))
            case ["jaw", w]:
                result.append(("jaw", number(w)))
            case ["base", x, y]:
                result.append(("base", number(x), number(y)))
            case _:
                raise ValueError("step_schema")
    return Proposal(binding, tuple(result), tuple(end)), notes


def run(source, snapshot, binding, notes, deadline, cancel):
    if not isinstance(source, str) or len(source) > 8192:
        raise ValueError("source_limit")
    data = {
        "objects": list(map(asdict, snapshot.objects)),
        "q": snapshot.q,
        "mobile": snapshot.profile == "mobile",
        "dock": snapshot.dock,
        "target": binding.target,
        "notebook": notes,
    }
    request = json.dumps({"source": source, "data": data}, allow_nan=False).encode()
    return parse(invoke(request, min(deadline, time.monotonic() + 3), cancel), binding)
