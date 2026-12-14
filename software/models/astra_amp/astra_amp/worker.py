"""Entered only inside a private bubblewrap root. stdin/stdout: one JSON value."""

import ctypes as c
import json
import os
import resource
import sys
import types

sys.path[:0] = ["/api", "/numeric"]
import kinematics as robot
import numpy as np


def isolate():
    if os.getuid() == 0 or any(os.path.exists(p) for p in ("/proc", "/dev", "/home", "/run")):
        raise RuntimeError("bad_root")
    for name, limit in [
        ("CPU", 2),
        ("AS", 384 * 1024**2),
        ("FSIZE", 0),
        ("CORE", 0),
        ("NOFILE", 8),
        ("NPROC", 0),
    ]:
        resource.setrlimit(getattr(resource, "RLIMIT_" + name), (limit, limit))
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = c.c_void_p
    ctx = c.c_void_p(lib.seccomp_init(0x00050001))  # default EPERM
    if not ctx.value:
        raise RuntimeError("seccomp")
    for name in [
        "read",
        "write",
        "close",
        "exit",
        "exit_group",
        "brk",
        "mmap",
        "mremap",
        "munmap",
        "mprotect",
        "madvise",
        "futex",
        "clock_gettime",
        "rt_sigaction",
        "rt_sigprocmask",
        "rt_sigreturn",
        "getpid",
        "gettid",
        "sigaltstack",
    ]:
        nr = lib.seccomp_syscall_resolve_name(name.encode())
        if nr < 0 or lib.seccomp_rule_add(ctx, 0x7FFF0000, nr, 0):
            raise RuntimeError("rule")
    if lib.seccomp_load(ctx):
        raise RuntimeError("seccomp_load")
    # Probe after loading the filter and before accepting any source.
    for fn, args in [(os.open, ("/api/worker.py", 0)), (c.CDLL(None).socket, (2, 1, 0))]:
        try:
            if fn(*args) != -1:
                os._exit(110)
        except PermissionError:
            pass


class Scene:
    def __init__(self, data):
        self.data = data

    def object(self, id):
        return next(o for o in self.data["objects"] if o["id"] == id)

    def points(self, id):
        return np.array(self.object(id)["points"])

    def jaws(self):
        return robot.jaws(self.data["q"])

    def dock(self):
        return self.data["dock"]


class Plan:
    def __init__(self, mobile):
        self.steps = []
        self.end = None
        if mobile:
            self.reposition = lambda distance_m, yaw_rad: self.add(["base", distance_m, yaw_rad])

    def add(self, step):
        if self.end or len(self.steps) >= 8:
            raise ValueError("segment ended")
        self.steps.append(step)

    def waypoint(self, q, duration_s):
        self.add(["arm", list(q), duration_s])

    def aperture(self, width_m):
        self.add(["jaw", width_m])

    def reobserve(self, view):
        self.end = ["reobserve", view]

    def finish(self, reason):
        self.end = ["finish", reason]


def main():
    # NumPy lazily loads masked-array support for floating point medians.
    np.median(np.array([0.0, 1.0]))
    np.linalg.eigh(np.eye(2))
    isolate()
    req = json.load(sys.stdin)
    data = req["data"]
    plan = Plan(data["mobile"])
    ns = {
        "np": np,
        "scene": Scene(data),
        "robot": types.SimpleNamespace(ik=robot.ik, fk=robot.fk),
        "plan": plan,
        "target_id": data["target"],
        "notebook": data["notebook"],
    }
    exec(req["source"], ns)  # noqa: S102 - intentional, after OS isolation
    print(
        json.dumps(
            {"steps": plan.steps, "end": plan.end, "notebook": ns["notebook"]}, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
