"""Optional end-to-end test in a temporary profile with installed desktop Chrome.

From the project directory: uv sync --frozen --group browser --extra bench
then .venv/bin/python tools/check_studio.py. Add --roam to run the same checks inside
Roam (npm ci --ignore-scripts in software/roam/tidybot-studio first).
No real devices, subscription, or existing feed files are used.
"""

import json
import sys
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


@contextmanager
def standalone(work, runs, tunnel, playwright, serving, errors):
    with serving(studio.create_server(0, runs, tunnel)) as port:
        chrome = playwright.chromium.launch(
            channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"]
        )
        tab = chrome.new_page(viewport={"width": 1360, "height": 900})
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.set_default_timeout(12000)
        tab.goto(f"http://127.0.0.1:{port}/")
        yield tab, tab
        chrome.close()


def main(work):
    roam = "--roam" in sys.argv
    if roam:
        from roam_browser import workspace
    else:
        workspace = standalone
    t.STATE_DIR = sim_monitor.STATE_DIR = work / ".local/state/tidybot"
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
        sync_playwright() as playwright,
        ThreadPoolExecutor(1) as pool,
        workspace(work, runs, tunnel, playwright, serving, errors) as (tab, page),
    ):
        expect(page.locator("#scene canvas")).to_be_visible()
        expect(page.locator("#cams img").first).to_be_visible()
        page.select_option("#viewmode", "top")
        page.click("#grid")
        page.click("#reset")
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
        page.click("nav [data-page=telemetry]")
        page.click("nav [data-page=setup]")
        page.click('[data-step="2"]')
        expect(page.locator("#done")).to_be_checked()
        page.click("nav [data-page=calibration]")
        for i, (ticks, angle) in enumerate([(2048, 0), (2560, 45), (2304, 22.5)]):
            page.fill(f"[name=ticks{i}]", str(ticks))
            page.fill(f"[name=angle{i}]", str(angle))
        page.click("#reference button.btn")
        expect(page.locator("#result")).to_contain_text("zero_ticks: 2048")
        page.fill("[name=angle2]", "40")
        page.click("#reference button.btn")
        expect(page.locator("#result")).to_contain_text("Independent check missed")
        with tab.expect_download() as download:
            page.get_by_text("Download A4 grids").click()
        assert download.value.failure() is None, (download.value.failure(), list(work.iterdir()))
        assert (
            ((work / "TidyBot-grid-A4.pdf") if roam else download.value.path())
            .read_bytes()
            .startswith(b"%PDF")
        )
        with tab.expect_download() as template:
            page.get_by_text("Configuration template").click()
        assert template.value.failure() is None
        template_file = (work / "bench.example.json") if roam else template.value.path()
        assert json.loads(template_file.read_text())["torque_off_confirmed"] is False
        outcome = job.result(timeout=45)
        assert outcome["success"], outcome
        page.click("nav [data-page=history]")
        page.click("#refresh")
        expect(page.locator("[data-run]")).to_be_visible()
        page.select_option("#profile", "fixed")
        expect(page.locator("#runlist")).to_contain_text("No matching simulations")
        page.select_option("#profile", "mobile")
        page.select_option("#verdict", "pass")
        page.fill("#search", "demo")
        page.click("[data-run]")
        expect(page.locator("#scrub")).to_be_visible()
        page.click("#depthToggle")
        page.wait_for_function(
            "() => [...document.querySelectorAll('#cams img')].some(i=>(i.dataset.version || i.src).includes('/api/depth/')&&i.complete&&i.naturalWidth>0)"
        )
        page.click('[aria-label="Expand front camera"]')
        page.wait_for_function("() => document.querySelector('#content img')?.naturalWidth>0")
        page.click("#close")
        page.click("nav [data-page=cameras]")
        expect(page.locator("#exposures")).to_contain_text("Recorded observations")
        page.locator("[data-exposure]").first.click()
        page.click("nav [data-page=monitor]")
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

        tab.mouse.move(*screen(-0.72, 1.05))
        tab.mouse.down()
        tab.mouse.move(*screen(1.75, -1.08), steps=5)
        tab.mouse.up()
        tab.mouse.click(*screen(1.3, -0.33))
        page.click("#homeGoal")
        expect(page.locator("#exportMission")).to_be_enabled()
        with tab.expect_download() as download:
            page.click("#exportMission")
        assert download.value.failure() is None, (download.value.failure(), list(work.iterdir()))
        mission = json.loads(
            ((work / "playroom.json") if roam else download.value.path()).read_text()
        )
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
        tab.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        assert tab.evaluate("document.documentElement.scrollWidth") <= 390
        assert not errors, errors
        print(
            "PASS: static preview, live MuJoCo, USB + Pi test feeds, expiry, calculator, PDF, history, verified replay depth, programs, playroom survey, drawn bounds, exported route, refusal, replay and mobile layout."
        )


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        main(Path(folder))
