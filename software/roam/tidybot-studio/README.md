# TidyBot Studio

**Setting up a robot for the first time?** Follow the [Raspberry Pi 5 walkthrough](../../robot/README.md) from SD card to wireless operation. This README covers the **desktop** side. Run commands on the computer hosting Roam, not in a terminal attached to the robot.

## Install on the Roam computer

Use a trusted checkout, the desktop account that owns the robot SSH key, and [Node.js](https://nodejs.org/) ≥26.15.1. Tested on Linux with Pi Roam 1.12.0. If you already run Roam, **use that installation**; don't start a second server. Otherwise, with a user-writable npm global prefix:

```sh
node --version
npm install --global --ignore-scripts @earendil-works/pi-roam@1.12.0
pi-roam
```

Open the owner link locally and keep it private. `pi-roam login --link` generates another if necessary. Install the plugin **once** via **Plugins → Add plugin** and select the `software/roam/tidybot-studio` folder, or use the CLI:

```sh
cd ~/tidybot
pi-roam status
pi-roam plugin install "$PWD/software/roam/tidybot-studio"
pi-roam plugin list
```

Confirm `tidybot.studio` is loaded. Open **Home → TidyBot Studio** as the owner. Switching modes closes the previous view; export any unsaved mission first. Studio never switches from simulation to hardware automatically.

| Mode | What supplies its data |
|---|---|
| **Physical robot** | [Monitor and camera services on the Pi](../../robot/README.md#2-install-the-monitor) over the [desktop SSH tunnel](../../robot/README.md#5-connect-studio). Watch RGB and passive depth here, see the current Wi-Fi name and IP in **Network**, check hardware and [set up Wi-Fi](../../robot/README.md#6-switch-to-wi-fi). Neither MuJoCo nor a model is needed. |
| **Simulation** | A [MuJoCo trial with `--publish`](../../docs/PI_HARNESS.md) on this computer. The plugin reads the latest decision snapshots from `~/.local/state/tidybot/sim.json`. No motor controls. |
| **Studio workspace** | The [full read-only debugger](#open-the-full-workspace) running on this computer, with its own private socket. This service is optional for the first two modes. |

**First-use calibration:** In the private TidyBot Robot chat, say “Guide me through calibration”. Stay on **Physical robot**. The same three stages appear in both places:

1. **Robot checks.** Fresh camera feeds, saved controller identities and Pi power flags are checked automatically. If you’ve just plugged everything in, leave the connections alone. If Studio can’t tell the two controllers apart, stop here. The UPS 5 V output powers the Pi via USB-C. Both driver boards have separate USB links; neither GPIO header is mated. Keep both driver supplies connected. Live USB changes require prior independent clearance. Never change a live power lead. Stop on any power warning. Hands-on work requires physical motor isolation.
2. **Arm and wheels.** Look from the side without touching anything. The illustration shows the robot prepared before plugging in: wheels resting on a level surface, blocked against rolling, and a stack of flat books supporting the forearm. In this view the SO-101 has one fixed lower finger and one hinged upper jaw. Don’t adjust the arm or books after plugging in. This is a visual reference only. A different or unidentified gripper requires a fresh arm comparison and stand review. Your progress is saved automatically. You can watch the camera previews, but motor tests remain on hold with this setup. **How does one arm recording work?** shows how the separate local check captures the five starting positions and tracks all five ranges in any order. Studio shows progress, not raw positions or safe limits. **What must be checked first?** explains the separate requirements for motor tests.
3. **Cameras.** After review, print one landscape A4 at 100%, check the scale, fold inward 90° without cutting, and centre the fold 600 mm ahead of the shoulder. Stay outside reach. Confirm once in chat. The Pi checks front alignment automatically. The hand camera still requires the robot to move its own arm. This is simulation only, so the Pi keeps it pending. Never aim the camera by hand.

**View details** shows saved checks, front alignment error and a local simulation replay of the 12 views. The replay never updates physical progress. [Setup and targeted retries](../../robot/README.md#8-first-use-calibration). The optional workspace’s USB setup is separate.

**For all robot commands**, open [TidyBot Robot in a second Roam tab](../../robot/README.md#7-create-the-remote-operator-session). The native SSH session and the Studio tunnel are independent. Setting up the SSH host doesn't start the tunnel, and a live picture doesn't sign you in to the SSH host. The operator uses OpenAI `gpt-6.3-astra` via Roam; the Pi monitor normally reports **model not configured**. Don't enable simulation inference to fix a physical connection. Studio has no robot command or approval endpoints. For emergencies use the physical power disconnect, not a prompt.

## Missing Linux ARM64 daemon

If SSH says **Matches the trusted key** and then **Pi can't run on this host's system (linux-arm64)**, the Roam server is missing the remote helper. Don't replace working SSH keys or install a second Roam server on the Pi. The published `@earendil-works/pi-env` package includes Linux ARM64; check the Roam installation on the desktop. For an incomplete package, reinstall the matching release.

**Only for a development checkout of Roam:** a native x86-64 Cargo build does not supply the Pi's binary. We used the `@earendil-works/pi-env` **1.12.0** release pinned by this plugin’s npm lockfile. For a source checkout with that same version, set `ROAM_SRC` to its actual root, not to TidyBot:

```sh
cd ~/tidybot/software/roam/tidybot-studio
ROAM_SRC="$HOME/roam"
node -p 'require(process.argv[1]).version' "$ROAM_SRC/packages/env/package.json"
npm ci --ignore-scripts
node -p 'require("./node_modules/@earendil-works/pi-env/package.json").version'
```

**Stop if the versions differ.** Use the release matching that Roam checkout. For matching versions, copy only the ARM64 file to the path Roam searches:

```sh
install -Dm755 node_modules/@earendil-works/pi-env/bin/pi-env-linux-arm64/pi-env \
  "$ROAM_SRC/packages/env/bin/pi-env-linux-arm64/pi-env"
```

If your Roam server sets `PI_ROAM_PI_ENV_DAEMONS`, it looks **only** in that directory instead of `packages/env/bin`. Preserve the `pi-env-linux-arm64/pi-env` subpath there. Retry **Test connection** and save. Roam transfers and verifies the helper over SSH. [Return to the remote session instructions](../../robot/README.md#7-create-the-remote-operator-session).

## Open the full workspace

On the **Roam server machine**, as the same user, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and check the [desktop prerequisites](../../models/astra_amp/README.md#run-from-softwaremodelsastra_amp). Then run:

```sh
cd ~/tidybot/software/models/astra_amp
uv sync --frozen --managed-python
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

**Physical checks (opt in):** From this folder after the development install, `node test/browser.mjs cameras` checks advancing RGB and depth images with real hardware on desktop and phone layouts. Use it only with the tunnel live, both 640 × 480 cameras running and motor power disconnected. `node test/browser.mjs network` checks the collapsed Network card on a Wi-Fi-connected Pi without scanning. `node test/browser.mjs wifi` requires both cameras and runs **Apply country & scan** for GB. Use it **only in the UK**, already configured for GB and connected by Ethernet. It does not join a network or submit credentials.

**Parity check:** After the npm install above, run the same end-to-end Chrome workflow against both interfaces from `software/models/astra_amp`. Each uses a temporary profile, a real offline MuJoCo trial and synthetic device feeds. The Roam variant starts a temporary plugin host and service; it does not use the installed instance.

```sh
uv sync --frozen --group browser --extra bench
.venv/bin/python tools/check_studio.py
.venv/bin/python tools/check_studio.py --roam
```
