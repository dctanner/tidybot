"""Optional end-to-end test in a temporary profile with installed desktop Chrome.

From the project directory: uv sync --frozen --group browser --extra bench
then .venv/bin/python tools/check_studio.py. Use the project venv for worker isolation.
No real devices, subscription, or existing feed files are used.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import numpy as np
from playwright.sync_api import expect, sync_playwright

from astra_amp import model, sim_monitor, studio, watch
from astra_amp import telemetry as t
from astra_amp.mock import Mock
from astra_amp.playroom import experiment
from astra_amp.session import trial


@contextmanager
def serving(server):
    with server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join(2)


def main(work):
    t.STATE_DIR = sim_monitor.STATE_DIR = work / "feeds"
    runs = work / "runs"
    relay = t.ThreadingHTTPServer(("127.0.0.1", 0), t.LocalHandler)
    relay.feed = work / "pi.json"
    errors = []

    def fixture(path, age=0):
        image = watch.image(np.full((64, 96, 3), 150, np.uint8))
        t.publish(
            path,
            {
                "timestamp": time.time() - age,
                "version": 1,
                "seq": 30,
                "q": model.HOME,
                "ticks": [2048] * 5,
                "front": image,
                "wrist": image,
                "depth": image,
            },
        )

    with (
        serving(relay) as tunnel,
        serving(studio.create_server(0, runs, tunnel)) as port,
        sync_playwright() as playwright,
        ThreadPoolExecutor(1) as pool,
    ):
        chrome = playwright.chromium.launch(
            channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"]
        )
        page = chrome.new_page(viewport={"width": 1360, "height": 900})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(12000)
        page.goto(f"http://127.0.0.1:{port}/")
        expect(page.locator("#scene canvas")).to_be_visible()
        expect(page.locator("#cams img").first).to_be_visible()
        page.click("#follow")
        job = pool.submit(
            trial,
            Mock("tray"),
            "mobile",
            "tray",
            0,
            45,
            runs / "demo",
            geometry="full",
            publish=True,
        )
        expect(page.locator("#connection")).to_contain_text("Receiving data")
        expect(page.locator("#cams img").first).to_be_visible()
        page.click("[data-mode=usb]")
        fixture(t.STATE_DIR / "usb.json")
        expect(page.locator("#liveStatus")).to_contain_text("2 / 2")
        page.click("#depthToggle")
        expect(page.locator("#depthToggle")).to_have_text("RGB")
        fixture(t.STATE_DIR / "usb.json", 5)
        expect(page.locator("#connection")).to_contain_text("Stale feed")
        expect(page.locator("#cams img").first).to_be_hidden()
        fixture(relay.feed)
        page.click("[data-mode=pi]")
        expect(page.locator("#connection")).to_contain_text("Receiving data")
        page.click("nav [data-page=telemetry]")
        expect(page.locator("#joints")).to_contain_text("2048")
        page.click("nav [data-page=setup]")
        expect(page.locator("#detail")).to_contain_text("SSH")
        page.click('[data-step="2"]')
        page.check("#done")
        page.click("nav [data-page=calibration]")
        for i, (ticks, angle) in enumerate([(2048, 0), (2560, 45), (2304, 22.5)]):
            page.fill(f"[name=ticks{i}]", str(ticks))
            page.fill(f"[name=angle{i}]", str(angle))
        page.click("#reference button.btn")
        expect(page.locator("#result")).to_contain_text("zero_ticks: 2048")
        page.fill("[name=angle2]", "40")
        page.click("#reference button.btn")
        expect(page.locator("#result")).to_contain_text("Independent check missed")
        with page.expect_download() as download:
            page.get_by_text("Download A4 grids").click()
        assert download.value.path().read_bytes().startswith(b"%PDF")
        outcome = job.result(timeout=45)
        assert outcome["success"], outcome
        page.click("nav [data-page=history]")
        page.click("#refresh")
        page.click("[data-run]")
        expect(page.locator("#scrub")).to_be_visible()
        page.click("#depthToggle")
        page.wait_for_function(
            "() => [...document.querySelectorAll('#cams img')].some(i=>i.src.includes('/api/depth/')&&i.complete&&i.naturalWidth>0)"
        )
        page.click("#wire")
        page.click("#reset")
        page.click("#play")
        page.click("#next")
        page.click("#allevents")
        page.click("#content .event-row:nth-child(2)")
        expect(page.locator("#content")).to_contain_text("Proposed Python")
        page.click("#close")
        # Test the actual editor download, not a hand-written mission.
        survey = runs / "survey"
        assert experiment(survey, "studio", fast=True)["status"] == "mapped"
        page.click("nav [data-page=map]")
        canvas = page.locator("#floorplan")
        expect(canvas).to_be_visible()
        page.click("#drawBox")
        rect = canvas.bounding_box()

        def screen(x, y):
            return rect["x"] + rect["width"] * (0.5 + (x - 0.4) / 4.6), rect["y"] + rect[
                "height"
            ] * (0.5 - y / 3.7)

        page.mouse.move(*screen(-0.72, 1.05))
        page.mouse.down()
        page.mouse.move(*screen(1.75, -1.08), steps=5)
        page.mouse.up()
        page.mouse.click(*screen(1.3, -0.33))
        page.click("#homeGoal")
        expect(page.locator("#exportMission")).to_be_enabled()
        with page.expect_download() as download:
            page.click("#exportMission")
        mission = json.loads(download.value.path().read_text())
        np.testing.assert_allclose(mission["bounds"], [-0.72, -1.08, 1.75, 1.05], atol=0.01)
        page.fill("#bound2", "1.31")
        expect(page.locator("#preview")).to_contain_text("inset")
        expect(page.locator("#exportMission")).to_be_disabled()
        result = experiment(
            runs / "route",
            "studio",
            saved=json.loads((survey / "map.json").read_text()),
            request=mission,
            fast=True,
        )
        assert result["reached"] and result["min_body_margin_m"] > 0
        page.click("#reloadMap")
        page.select_option("#route", "route")
        page.check("#enc")
        expect(page.locator("#route-state")).to_contain_text("arrived")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        assert not errors, errors
        chrome.close()
        print(
            "PASS: static preview, live MuJoCo, USB + Pi test feeds, expiry, calculator, PDF, history, verified replay depth, programs, playroom survey, drawn bounds, exported route, refusal, replay and mobile layout."
        )


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        main(Path(folder))
