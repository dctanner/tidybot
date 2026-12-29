"""One task loop. Provider cannot submit commands, see the seed, or award credit."""

import hashlib
import json
import math
import queue
import threading
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

from . import cad, provider, runner, validate
from .perception import hold_evidence
from .sim import Sim, mj


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def guard(sim, cancel):
    if cancel.is_set():
        sim.stop("cancelled")
    if time.monotonic() >= sim.deadline:
        sim.stop("timeout")
    if sim.fault:
        raise RuntimeError(sim.fault)


def ask(client, snapshot, history, sim, cancel):
    # Do not rely solely on an SDK's per-read timeout for a wall-clock deadline.
    inbox = queue.Queue()

    def call():
        try:
            inbox.put(client.ask(snapshot, history, sim.deadline - time.monotonic()))
        except Exception as exc:  # noqa: BLE001 - sanitize SDK errors at the trust boundary
            inbox.put(exc)

    threading.Thread(target=call, daemon=True).start()
    while True:
        guard(sim, cancel)
        try:
            result = inbox.get(timeout=0.02)
        except queue.Empty:
            continue
        guard(sim, cancel)
        if isinstance(result, Exception):
            if isinstance(result, RuntimeError):
                raise result
            raise RuntimeError("provider_" + type(result).__name__)  # noqa: TRY004
        return result


def evidence(out, snapshot):
    stem = f"{snapshot.seq:03}"
    for view in ("front", "wrist"):
        (out / f"{stem}-{view}.png").write_bytes(getattr(snapshot, view))
    save(
        out / f"{stem}-measurement.json",
        {
            "streams": list(map(asdict, snapshot.streams)),
            "age_s": time.monotonic() - snapshot.streams[0].capture,
            "q": snapshot.q,
            "odom": snapshot.odom,
            "dock": snapshot.dock,
            "objects": list(map(asdict, snapshot.objects)),
        },
    )


def trial(
    client, profile, scenario, seed, seconds, out, cancel=None, geometry="proxy", publish=False
):
    out.mkdir(parents=True, exist_ok=False)
    cancel = cancel or threading.Event()
    start = time.monotonic()
    deadline = start + seconds
    log = []
    history = []
    notes = {}
    failures = 0
    reason = "turn_limit"
    aborted = True
    budget = getattr(client, "budget", None)
    before = budget.spent if budget else 0
    tokens = len(budget.tokens) if budget else 0
    sim = Sim(profile, seed, scenario, geometry)
    if publish:
        from .sim_monitor import Monitor

        monitor = Monitor(sim, scenario, seed)
    package = Path(__file__).parent
    manifest = {
        "model": client.model,
        "profile": profile,
        "scenario": scenario,
        "seed": seed,
        "backend": "sim",
        "geometry": geometry,
        "cad_hash": cad.fingerprint() if geometry in ("cad", "full") else None,
        "calibration": sim.calibration,
        "episode": sim.episode,
        "mujoco": mj.__version__,
        "seconds": seconds,
        "robot": digest(sim.description.encode()),
        "transport": getattr(
            client, "transport", "offline" if client.model == "mock-v1" else "api"
        ),
        "prompt": digest(getattr(client, "brief", provider.BRIEF).encode()),
        "code": {p.name: digest(p.read_bytes()) for p in sorted(package.glob("*.py"))},
    }
    lock = package.parent / "uv.lock"
    if lock.is_file():
        manifest["lockfile"] = digest(lock.read_bytes())
    if manifest["transport"] == "chatgpt-subscription":
        manifest["bridge"] = digest((package / "subscription.mjs").read_bytes())
    if publish:
        monitor.meta.update(model=client.model, transport=manifest["transport"])
    if manifest["transport"].startswith("pi-"):
        from .pi_session import ROBOT

        manifest["billing"] = "roam-session" if not budget else "openai-api"
        manifest["harness"] = {
            name: digest((ROBOT / name).read_bytes())
            for name in ("harness.mjs", "simulation.mjs", "package-lock.json")
        }
    if budget:
        manifest["pricing"] = {
            "input": budget.input,
            "output": budget.output,
            "max_input": budget.limit,
            "cap": budget.cap,
        }
    save(out / "manifest.json", manifest)
    (out / "fixture.xml").write_text(sim.description)
    try:
        sim.observe()  # initialize graphics before the scored clock
        sim.start(deadline)
        cancel.wait(0.08)
        guard(sim, cancel)
        snap = sim.observe()
        evidence(out, snap)
        if publish:
            monitor.observe(snap)
        for turn in range(12):
            guard(sim, cancel)
            if not snap.objects:
                reason = "no_target"
                break
            request = {"snapshot": snap.seq, "turn": turn + 1}
            log.append(request)
            sent = time.monotonic()
            tool, args = ask(client, snap, history, sim, cancel)
            request.update(
                tool=tool,
                args=args,
                call_id=getattr(client, "pending", None),
                latency=time.monotonic() - sent,
            )
            if tool in ("report_complete", "give_up"):
                reason = tool
                aborted = tool != "report_complete"
                break
            try:
                if tool == "inspect_view":
                    if args["view"] not in ("front", "wrist"):
                        raise ValueError("view")
                    result = {"view": args["view"], "status": "fresh"}
                elif tool == "run_program":
                    binding = validate.bind(snap, "retain" if sim.retention else "block")
                    program = args["source"]
                    (out / f"{turn + 1:02}-program.py").write_text(program)
                    proposal, pending = runner.run(program, snap, binding, notes, deadline, cancel)
                    request["proposal"] = asdict(proposal)
                    if not proposal.steps and proposal.end[0] == "finish":
                        reason = "finish:" + proposal.end[1]
                        break
                    guard(sim, cancel)
                    fresh = sim.observe()
                    segment = validate.validate(
                        proposal, binding, snap, fresh, sim.d.ctrl.copy(), deadline
                    )
                    guard(sim, cancel)
                    sim.submit(segment)
                    while (record := sim.poll(segment.id)) is None:
                        guard(sim, cancel)
                        cancel.wait(0.01)
                    result = asdict(record)
                    notes = pending
                    result["notebook"] = notes
                    cancel.wait(0.28)
                    guard(sim, cancel)
                    if sim.retention and any(
                        step[0] == "jaw" and step[1] < 0.026 for step in proposal.steps
                    ):
                        # Fixed observation interval for the independent retention test.
                        cancel.wait(2.1)
                        guard(sim, cancel)
                else:
                    raise ValueError("unknown_tool")
            except ValueError as exc:
                failures += 1
                result = {"rejected": str(exc)}
                if client.model == "mock-v1" or failures > 2:
                    request["result"] = result
                    reason = "rejected:" + str(exc)
                    break
            request["result"] = result
            history.append(result)
            snap = sim.observe()
            result["evidence"] = hold_evidence(snap, sim.d.ctrl[4])
            evidence(out, snap)
            if publish:
                monitor.observe(snap)
            if tool == "run_program" and "rejected" not in result and proposal.end[0] == "finish":
                reason = "finish:" + proposal.end[1]
                aborted = False
                break
        guard(sim, cancel)
    except (RuntimeError, ValueError, TimeoutError, KeyboardInterrupt) as exc:
        reason = str(exc) or "interrupted"
        sim.stop(reason)
        aborted = True
    finally:
        sim.close()
        if hasattr(client, "close"):
            client.close()
        elapsed = time.monotonic() - start
        save(out / "tools.json", log)
        columns = [
            "time",
            *["command" + str(i) for i in range(sim.m.nu)],
            *[f"q{i}" for i in range(5)],
            *[f"torque{i}" for i in range(5)],
        ]
        np.savetxt(
            out / "trajectory.csv",
            np.array(sim.trace),
            delimiter=",",
            header=",".join(columns),
            comments="",
        )
        verdict = asdict(sim.grader.report(aborted or sim.fault))
        save(
            out / "evaluator.json",
            {
                "verdict": verdict,
                "events": sim.grader.events,
                "initial": sim.grader.start.tolist() if sim.grader.start is not None else None,
                "final": sim.d.body("item").xpos.tolist() if sim.grader.start is not None else None,
            },
        )
        summary = dict(
            model=client.model,
            scenario=scenario,
            geometry=geometry,
            transport=manifest["transport"],
            profile=profile,
            seed=seed,
            reason=sim.fault or reason,
            elapsed_s=elapsed,
            turns=len(log),
            missed=sum(x > 0.02 for x in sim.late),
            max_lag_s=max(sim.late, default=0),
            rejected=failures,
            usd_reserved_or_used=budget.spent - before if budget else 0,
            tokens=budget.tokens[tokens:] if budget else getattr(client, "tokens", []),
            **verdict,
        )
        if sim.mobile:
            R = sim.d.body("mount").xmat
            summary["actual_yaw_rad"] = math.atan2(R[3], R[0])
            summary["encoder_yaw_rad"] = sim.odometry()[1]
            summary["retained_at_end"] = sim.grader.both and sim.grader.airborne
        save(out / "summary.json", summary)
    return summary
