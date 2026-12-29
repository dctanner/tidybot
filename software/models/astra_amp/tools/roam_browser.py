"""Attach Playwright only to the throwaway Chrome profile of our Roam component test."""

import os
import signal
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from astra_amp.studio_roam import create_server


@contextmanager
def workspace(work, runs, tunnel, playwright, serving, errors):
    plugin = Path(__file__).resolve().parents[3] / "roam/tidybot-studio"
    chrome = work / "chrome"
    chrome.write_text("""#!/bin/sh
for arg do
  case "$arg" in --user-data-dir=*) printf %s "${arg#*=}" > "$HOME/profile";; esac
done
exec google-chrome --enable-unsafe-swiftshader "$@"
""")
    chrome.chmod(0o700)
    env = dict(os.environ, HOME=str(work), CHROMIUM_BIN=str(chrome))
    with create_server(runs, tunnel) as server, serving(server):
        job = subprocess.Popen(
            ["node", "test/browser.mjs", "workspace"], env=env, cwd=plugin, start_new_session=True
        )
        try:
            for _ in range(300):
                if job.poll() is not None:
                    raise RuntimeError("Component test exited early")
                if (work / "profile").is_file():
                    file = Path((work / "profile").read_text()) / "DevToolsActivePort"
                    if file.is_file() and file.read_text():
                        break
                time.sleep(0.1)
            else:
                raise RuntimeError("Roam browser not ready")
            browser = playwright.chromium.connect_over_cdp(
                "http://127.0.0.1:" + file.read_text().splitlines()[0]
            )
            tab = browser.contexts[0].pages[0]
            for _ in range(50):
                candidates = [p for p in browser.contexts[0].pages if p.url.startswith("http:")]
                if candidates:
                    tab = candidates[-1]
                    break
                tab.wait_for_timeout(100)
            tab.on("pageerror", lambda error: errors.append(str(error)[:500]))
            tab.on(
                "console",
                lambda msg: errors.append(msg.text[:180]) if msg.type == "error" else None,
            )
            # The Roam runner uses an isolated Chrome context. Redirect downloads only
            # in that context; neither the default profile nor a desktop folder is used.
            cdp = tab.context.new_cdp_session(tab)
            target = cdp.send("Target.getTargetInfo")["targetInfo"]
            dl = browser.new_browser_cdp_session()
            dl.send(
                "Browser.setDownloadBehavior",
                {
                    "behavior": "allow",
                    "downloadPath": str(work),
                    "eventsEnabled": True,
                    "browserContextId": target["browserContextId"],
                },
            )
            tab.set_default_timeout(15000)
            for _ in range(200):
                for frame in tab.frames:
                    if frame != tab.main_frame and frame.locator("#scene").count():
                        yield tab, frame
                        tab.evaluate("document.body.dataset.parity='passed'")
                        assert job.wait(15) == 0
                        return
                if job.poll() is not None:
                    break
                tab.wait_for_timeout(100)
            print("Workbench not loaded:", tab.locator("body").inner_text()[:300], errors)
            raise RuntimeError("Workbench unavailable")
        finally:
            if job.poll() is None:
                os.killpg(job.pid, signal.SIGTERM)
                job.wait(5)
