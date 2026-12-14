import math
import threading
import time
from dataclasses import replace

import numpy as np
import pytest

from astra_amp import mock, runner, validate
from astra_amp.cli import main
from astra_amp.contracts import Proposal
from astra_amp.sim import Sim


@pytest.fixture(scope="module")
def snapshot():
    with Sim() as sim:
        return sim.observe()


def program(snapshot, src, seconds=3, event=None):
    return runner.run(
        src,
        snapshot,
        validate.bind(snapshot),
        {},
        time.monotonic() + seconds,
        event or threading.Event(),
    )


def test_isolation_real_kernel(snapshot, monkeypatch):
    monkeypatch.setenv("SECRET_TEST", "must_not_be_in_child")
    p, notes = program(
        snapshot,
        """
import ctypes,os,sys
assert 'SECRET_TEST' not in os.environ
assert 'mujoco' not in sys.modules
assert not hasattr(plan,'reposition')
assert os.getuid()!=0
for path in ('/api/kinematics.py','/dev/null','/proc/self/environ','/etc/passwd','/tmp/x'):
    try:
        os.open(path,os.O_RDONLY)
    except PermissionError:
        continue
    raise AssertionError(path)
lib=ctypes.CDLL(None)
assert lib.socket(2,1,0)==-1 and lib.socket(1,1,0)==-1
assert lib.fork()==-1
assert lib.execve(b'/py/bin/python3.12',None,None)==-1
notebook['median']=float(np.median(scene.points(target_id)[:,0]))
plan.finish('ok')
""",
    )
    assert p.end == ("finish", "ok") and notes["median"] > 0.10
    p, _ = program(snapshot, "plan.finish(str(len(notebook)))")
    assert p.end[1] == "0"


@pytest.mark.parametrize(
    "source",
    [
        "import os;os._exit(4)",
        "import socket",
        'print("x"*20000)',
        'plan.steps=[["jaw",float("nan")]];plan.finish("bad")',
        'plan.waypoint([1],1);plan.reobserve("front")',
        "x=bytearray(600000000)",
        "plan.reposition(1,2)",
        'print("{}")',
        'plan.aperture(True);plan.finish("x")',
    ],
)
def test_worker_death_or_malformed(snapshot, source):
    with pytest.raises(ValueError):
        program(snapshot, source)


def test_timeout_and_cancel(snapshot):
    with pytest.raises(RuntimeError, match="worker_timeout"):
        program(snapshot, "while True: pass", 0.3)
    event = threading.Event()
    threading.Timer(0.1, event.set).start()
    with pytest.raises(RuntimeError, match="cancelled"):
        program(snapshot, "while True: pass", event=event)


def test_revalidate_and_replay():
    with Sim() as sim:
        old = sim.observe()
        proposal, _ = program(old, mock.HOVER)

        def check(p, fresh, deadline=1e10):
            return validate.validate(p, proposal.binding, old, fresh, sim.d.ctrl, deadline)

        start = sim.d.ctrl.copy()
        with pytest.raises(ValueError, match="over_budget"):
            check(proposal, sim.observe(), time.monotonic() + 0.01)
        with pytest.raises(ValueError, match="binding"):
            check(
                replace(proposal, binding=replace(proposal.binding, episode="wrong")), sim.observe()
            )
        fresh = sim.observe()
        with pytest.raises(ValueError, match="target_changed"):
            check(
                proposal, replace(fresh, objects=(replace(fresh.objects[0], high=(0.3, 0, 0.04)),))
            )
        with pytest.raises(ValueError, match="expired"):
            sim.submit(replace(check(proposal, fresh), expires=0))
        np.testing.assert_equal(start, sim.d.ctrl)
        segment = check(proposal, sim.observe())
        sim.submit(segment)
        while not sim.poll(segment.id):
            sim.tick()
        with pytest.raises(ValueError, match="repeated"):
            sim.submit(segment)
        sim.stop("estop")
        with pytest.raises(ValueError, match="estop"):
            sim.submit(segment)


@pytest.mark.parametrize(
    "step,reason",
    [
        (("base", 0.01, 0), "no_base"),
        (("jaw", 0.5), "aperture"),
        (("arm", (1.0, 0, 0, 0), 2), "joint"),
        (("arm", (math.nan, 0, 0, 0), 2), "joint"),
        (("arm", (0.6, 0, 0, 0), 0.1), "slew"),
        (("arm", (0.7, 0.6, 0.8, 0), 2), "approach_clearance"),
        (("arm", (-0.4, 1.3, 1.5, 0), 2), "floor|collision"),
        (("arm", (0.1, 0.2, 1.0, 0), 5), "time_limit"),
    ],
)
def test_reject_without_motion(step, reason):
    with Sim() as sim:
        a = sim.observe()
        b = validate.bind(a)
        t = sim.d.time
        proposal = Proposal(b, (step,), ("reobserve", "front"))
        with pytest.raises(ValueError, match=reason):
            validate.validate(proposal, b, a, sim.observe(), sim.d.ctrl, 1e10)
        assert sim.path is None and sim.d.time == t


@pytest.mark.parametrize(
    "args",
    [
        ["run", "--backend", "bench"],
        ["preflight", "--backend", "robot"],
        ["run", "--provider", "openai"],
        [
            "run",
            "--provider",
            "openai",
            "--allow-paid",
            "--budget-usd",
            "nan",
            "--verified-pricing",
            "1",
            "1",
            "10000",
        ],
    ],
)
def test_cli_no_hardware_or_implicit_spend(monkeypatch, args):
    monkeypatch.setattr("sys.argv", ["tidybot", *args])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2
