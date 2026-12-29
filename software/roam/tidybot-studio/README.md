# TidyBot Studio

Install this folder from **Plugins → Add plugin** on the desktop running Pi Roam. Open **Home → TidyBot Studio** as an owner. Choose a tab explicitly. Switching tabs closes the previous view, so export any unsaved mission first. There is no automatic fallback between simulation and hardware.

- **Physical robot** — [install the robot service and start the private SSH tunnel](../../robot/README.md). The robot runs the standalone Pi SDK. The app talks only to `~/.local/state/tidybot/roam.sock`. Motion is locked unless a local operator prepares a single isolated wheel test. Software stop does not replace a physical cutoff.
- **Simulation** — [run a MuJoCo trial with `--publish`](../../docs/PI_HARNESS.md) on the Roam machine. The app reads the private latest sample at `~/.local/state/tidybot/sim.json`, shows front and wrist decision snapshots, model, transport, profile and joint positions, and clears stale feeds. No motor controls.
- **Studio workspace** — the full [standalone Studio](../../models/astra_amp/README.md#tidybot-studio--read-only-web-debugger) inside Roam. The first two tabs work without this service.

## Open the full workspace

From the TidyBot checkout on the **Roam server machine**, as the same local user, run:

```sh
cd software/models/astra_amp
uv sync --frozen
.venv/bin/tidybot-studio --roam
```

Leave the terminal running, then choose **Home → TidyBot Studio → Studio workspace**. If the tab was open already, click **Retry connection**. No second browser, public port, API key or physical device is required. Stop the service with Ctrl-C. Use `--runs <directory>` to select a different trusted artifact library.

| Workspace page | What you can do |
|---|---|
| Monitor | Orbit the CAD model, switch viewpoints, toggle grid and collision geometry, expand the viewport, watch a published simulation or scrub a verified replay. Inspect the event log and proposed Python. |
| Cameras and Telemetry | Open paired captures, switch RGB/depth, inspect measured joints, plots, host health, timing and run diagnostics. |
| Run history | Refresh, search and filter local episodes by result and arm profile. Replays never execute saved Python. |
| Playroom map | Load a [survey](../../models/astra_amp/PLAYROOM.md), draw bounds, add goals, preview a route, export the mission and compare navigation traces. The download goes to the browser device, not necessarily the Roam server. |
| Setup guide and Calibration | Review the browser checklist, download A4 targets and the configuration template, calculate servo references and inspect calibration profiles. No device writes. |

**Local USB** reads the [disarmed watcher](../../models/astra_amp/BENCH.md) on the server machine, not devices on a remote browser. **Raspberry Pi** reads status from the same SSH tunnel as the physical console. For the standalone telemetry relay instead, start the workspace with `--roam --pi-port 8741` and configure its [loopback SSH forward](../../models/astra_amp/README.md#tidybot-studio--read-only-web-debugger). Neither opens a camera or servo bus itself.

The service listens on a private `~/.local/state/tidybot/studio.sock`, not TCP. Roam signs a single-use address for the owner. The sandboxed frame runs the same HTML, CSS, JavaScript and vendored Three.js as standalone Studio. Data travels through an owner-only bridge limited to read-only Studio resources. There is no frame path to robot commands, approvals or model calls. Keep the checkout and local service account trusted.

## Inference and tests

**Session inference:** The plugin also registers a switchable TidyBot simulation tool for agents. `tidybot__studio__simulation__turn` sends one simulation turn to the session's authorized OpenAI provider. This can incur model charges. It has no filesystem, hardware or robot permissions. Use only for an authorized live simulation via [the Code Mode example](../pi-sim.js). New installations seed `turn` off. Follow the [session setup instructions](../../docs/PI_HARNESS.md) to enable it only for the intended session. Opening Studio does not call a model.

**Development:** With Node ≥26.15.1, from this folder, `npm ci --ignore-scripts`, `npm run format`, `npm run check`, `npm test`, `npm run test:page` (Chrome or Chromium, without a robot tunnel). `npm run test:live` requires a currently published `pi-roam` trial. It opens a Roam test server in Chrome and checks actual images and advancing samples. The test runner stages a clean source copy outside its host dependencies to reproduce the installed plugin layout.


**Parity check:** After the npm install above, run the same end-to-end Chrome workflow against both interfaces from `software/models/astra_amp`. Each uses a temporary profile, a real offline MuJoCo trial and synthetic device feeds. The Roam variant starts a temporary plugin host and service; it does not use the installed instance.

```sh
uv sync --frozen --group browser --extra bench
.venv/bin/python tools/check_studio.py
.venv/bin/python tools/check_studio.py --roam
```
