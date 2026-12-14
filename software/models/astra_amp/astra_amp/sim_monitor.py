"""Optional off-loop live observer. Control never waits on a file, image or browser."""

import base64
import threading
import time

from .telemetry import STATE_DIR, publish


class Monitor:
    def __init__(self, sim, scenario, seed):
        self.sim = sim
        self.meta = {
            "profile": sim.profile,
            "scenario": scenario,
            "seed": seed,
            "geometry": sim.geometry,
            "id": sim.episode,
        }
        self.images = {}
        self.thread = threading.Thread(target=self._worker, daemon=True)

    def observe(self, snapshot):
        self.images = {
            "front": base64.b64encode(snapshot.front).decode(),
            "wrist": base64.b64encode(snapshot.wrist).decode(),
            "image_time": time.time(),
        }
        if self.thread.ident is None:
            self.thread.start()

    def _worker(self):
        sim = self.sim
        seq = 0
        while not sim.closed.is_set():
            seq += 1
            with sim.lock:
                if sim.fault:
                    return
                sample = {
                    "version": 1,
                    "timestamp": time.time(),
                    "seq": seq,
                    "q": sim.q,
                    "qpos": sim.d.qpos.tolist(),
                    "command": sim.d.ctrl[:5].tolist(),
                    "torque": (sim.d.actuator_force[:5] + sim.d.qfrc_applied[sim.dof]).tolist(),
                    "meta": self.meta,
                    **self.images,
                }
            try:
                publish(STATE_DIR / "sim.json", sample)
            except OSError:
                return
            sim.closed.wait(0.1)
