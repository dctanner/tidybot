# TidyBot · Astra simulation and USB calibration

Headless MuJoCo implementation of the opening simulation increments in `../../docs/ASTRA_MANIPULATION_PLAN.md`. **Motion in this package is simulation-only.** USB commissioning is observation-only. `mock-v1` is a scripted integration test, never a fallback for a failed model call. Live Astra trials use a separate opt-in provider. See [USB setup and printable target](BENCH.md). Full Phase 1 release gates remain open.

**Gripper:** All three geometries use the stock SO-ARM101 (SO-101) fixed finger and hinged moving jaw. The [desktop evidence](DESKTOP_RESULTS.md), [CAD campaign](CAD_RESULTS.md) and [proxy baseline](RESULTS.md) predate the current chassis datums and wrist camera mount. Re-survey maps, measure new encoder references and recalibrate. Old trajectories do not verify this model.

**Looking for your real robot’s cameras?** Follow the [Pi 5 + Studio setup](../../robot/README.md). Choose **Physical robot** in Roam for the live previews, or **Studio workspace → Raspberry Pi** with `--roam`. The remote operator session is separate from both simulation providers below. The standalone HTTP relay on port 8741 does **not** read the Pi’s camera-service previews.

## Run the Pi agent

Use the [shared Pi harness guide](../../docs/PI_HARNESS.md) for installation, costs and live results. `--provider pi` runs one standalone Pi SDK episode with explicit API-key billing limits. `--provider pi-roam` uses that same agent with a Roam session relay; start it with the Code Mode helper, not the CLI alone. Both support a single fixed trial or tray mission, not a live suite. No OpenAI calls occur by default. The older `subscription` and `openai` options below are comparison paths, not the Pi session.

`--publish` also feeds **Home → TidyBot Studio → Simulation** in [the Roam plugin](../../roam/tidybot-studio/README.md) on this desktop. The full debugger below also runs in the Studio workspace tab. The [robot service](../../robot/README.md) is not needed for simulation.

## TidyBot Studio · read-only web debugger

**In Pi Roam:** Start `.venv/bin/tidybot-studio --roam` instead of the HTTP command below, then open **Home → TidyBot Studio → Studio workspace**. The same monitor, map, camera, telemetry, history, setup and calibration pages run inside Roam. The [workspace guide](../../roam/tidybot-studio/README.md#open-the-full-workspace) covers its private socket and browser tests. By default the Raspberry Pi page uses the physical console’s SSH socket. `--pi-port` explicitly selects the legacy relay instead.

For the single-room navigator, see [Playroom mapping, user boundaries and verification](PLAYROOM.md). Open **Simulation → Playroom map** to draw a rectangle, preview routes, export a mission and compare wheel odometry with the depth-corrected trace. This is a simulation-only navigation mode, separate from pickup and tray trials.

From `software/models/astra_amp` in the complete repository:

```sh
uv sync --frozen --extra bench
.venv/bin/tidybot-studio --pi-port 8741
# Open http://127.0.0.1:8740/ on this desktop.
```

- **Simulation** loads a local CAD replay or a labeled static preview. Select a run, orbit the model, toggle the collision overlay, scrub or step through decisions, and open an event to see the program and host result. The trace countercheck uses only recorded inputs in a private MuJoCo instance, never the saved Python or XML. RGB images are decision snapshots, not continuous video. Depth is reconstructed from verified poses. A mismatch disables that depth view and object playback. Studio skips runs whose calibration does not match the current gripper and geometry, leaving their files untouched. To follow an active run, select **Watch live** and run `.venv/bin/tidybot run --geometry full --profile mobile --scenario tray --publish` in a second terminal. Use **Run history → Refresh** after completion. `--runs` sets the trusted artifact root; the default is `software/runs/astra_amp`.
- **Local USB** lists attached devices without opening their streams. Use **Setup guide**, [BENCH.md](BENCH.md) and **Calibration** before watching any physical feedback. Start only a named source from a separate terminal, e.g. `.venv/bin/tidybot-watch --source wrist --config ../../runs/astra_amp/my-bench/devices.json`. Sources: `wrist`, `front` (RGB-D), `ticks` (raw read-only servo feedback), `pose` (both cameras and arm). Stop the watcher before running the capture or calibration CLI. The calculator checks three measurements per joint locally. Its values are not written to devices. Reviewing steps is a browser checklist, not hardware clearance.
- **Raspberry Pi in standalone HTTP Studio only** uses a separate explicit SSH tunnel. From this package on the Pi run `python3 astra_amp/telemetry.py --port 8741` (standard library only). On the desktop run `ssh -N -L 127.0.0.1:8741:127.0.0.1:8741 robot@tidybot-01.local` with your trusted hostname. The relay reports inventory and host health; camera and joint data require a separate producer, e.g. the same watcher with `--target robot` and dependencies installed on the Pi. Use synchronized clocks. This is not a drive controller.

The server and relay listen only on loopback. Do not expose them to other hosts. They have no configuration-write, process-launch, motor, torque, or model-call endpoint. Local users on the same computer may read the displayed data. Producers atomically replace the latest private sample in `~/.local/state/tidybot/{sim,usb,robot}.json`; the watcher removes its sample on normal exit. Data older than two seconds is hidden. For headless checks on this desktop use `uv sync --frozen --group browser --extra bench` then `.venv/bin/python tools/check_studio.py` (installed Chrome, temporary profile, mock MuJoCo trial and synthetic USB/Pi feeds).

## Run from `software/models/astra_amp`

Tested on Linux x86-64 with uv-managed CPython 3.12, EGL, `/usr/bin/bwrap` 0.11.1, unprivileged user namespaces and `libseccomp.so.2` (Debian/Ubuntu library layout). The numerical worker fails closed if this setup is unavailable. No display, hardware drivers or keys are required.

```sh
uv sync --frozen
.venv/bin/python -m pytest -q
.venv/bin/tidybot preflight --backend sim --profile fixed
.venv/bin/tidybot run --profile fixed --scenario block --provider mock --seed 0
.venv/bin/tidybot run --suite parked --out ../../runs/astra_amp/my-ten
.venv/bin/python tools/audit.py ../../runs/astra_amp/my-ten
.venv/bin/tidybot run --profile mobile --demo turn
```

Use a **new** output directory each time. A single default run takes about 11 seconds on the development desktop. `--demo hover` stops after a fresh wrist image. `--scenario unreachable` or `empty` exercises refusal (nonzero exit because no block was deposited). `--demo turn` measures retention and positive yaw, not placement: the full pick-and-place `success` field stays false. Without `--demo turn` the mobile block run stays parked on an unlocked differential base. `--suite parked` always uses ten development placements, not held-out evaluation layouts. Ctrl-C ends a trial; there is no physical actuator command, resume or arming path.

Each directory includes `manifest.json`, `fixture.xml`, marked front and wrist PNGs, measured points, program sources, `tools.json`, 50 Hz `trajectory.csv`, `summary.json` and separate `evaluator.json`. Do not run the saved programs directly. To replay only the local physics and compare measured joints, or render the validated trace with an optional system ffmpeg and DejaVu Sans:

```sh
.venv/bin/python -m astra_amp.replay ../../runs/astra_amp/my-ten/0
.venv/bin/python tools/render_trace.py ../../runs/astra_amp/my-ten/0
```

## Use the hardware export

`--geometry cad` loads the checked-in mechanism selected by [hardware/cad/current-consumers.json](../../../hardware/cad/current-consumers.json). The public snapshot uses simplified wheel and hub visuals rather than redistributing supplier CAD. The default `--geometry proxy` is self-contained. Run CAD tests in the full checkout, not a standalone wheel. No CAD generators are run. Missing or mismatched assets fail rather than falling back to the proxy.

```sh
.venv/bin/tidybot preflight --geometry cad
.venv/bin/tidybot run --geometry cad --profile fixed --provider mock
.venv/bin/tidybot run --geometry cad --profile mobile --demo turn
.venv/bin/python tools/hold_control.py --seed 0
```

`cad.py` preserves the native SO-101 joint frames, axes, limits and six arm meshes in the policy frame. Both simulation and preview replace the proxy arm. Each finger mesh is split into palm, link and distal pad hulls so a single convex hull cannot fill the grasp opening. Only the two distal patches count as pad contact. The analytic jaw model approximates the curved fingertips. Inertias use convex geometry with assumed masses. The chassis, wheels and stand remain simplified, as do servos, friction and optics. The CAD hash in each manifest covers the original MJCF and imported STLs; replay needs the same checkout. `tools/hold_control.py` is an accelerated evaluator-only mechanical test, not model evidence.

`--geometry full --profile mobile` adds the checked-in chassis, panel, mount and wheel meshes to both sensor views, with the CAD axle positions, narrower wheel contacts and conservative solid shell guards. The body mass distribution, simplified tire surfaces, caster friction, drive gains and camera models still require physical measurements. The `cad` geometry uses simpler chassis guards.

## Further simulation and calibration commands

```sh
# Offline, continuous-time MuJoCo runs. Suites take minutes.
.venv/bin/tidybot run --geometry cad --suite shapes --profile fixed
.venv/bin/tidybot run --geometry cad --suite shapes --profile mobile
.venv/bin/tidybot run --geometry cad --suite tray --profile fixed
.venv/bin/tidybot run --geometry full --profile mobile --scenario tray
.venv/bin/tidybot run --geometry full --profile mobile --scenario wrong-box  # expected refusal
.venv/bin/tidybot run --geometry full --profile mobile --scenario obstructed  # expected refusal
.venv/bin/python -m astra_amp.recognition --screens 1 --out ../../runs/astra_amp/screen-example
.venv/bin/python -m astra_amp.corridor --case all --out ../../runs/astra_amp/route-example
.venv/bin/tidybot-calibrate demo --out ../../runs/astra_amp/grid-example
```

The corridor experiment runs seven simulation-only component cases: one room, straight doorway crossing, blocked lane, cart moved aside after stopping, wrong tag, lost front depth and bad odometry. It uses fresh depth and the encoder displacement before each bounded straight step, with a diagnostic occupancy log. It assumes a surveyed clear starting footprint, known corridor heading and no stairs. It is not a room explorer or a full cleanup mission.

The shape suite is a retention test, not deposition. The instrumented lane contains one central test item, a wall and an off-axis distractor. The program sees depth measurements, not a class label or pose. Single cases use `--scenario retain-{block,car,ball,ring,brick,duck}`. A tray trial requires the designated marker and measured rim. It only supports straight travel inside the surveyed lane, up to 40 mm per segment, with fresh RGB-D and odometry checks between segments. The tag position encodes the tray offset. The independent grader checks floor contact inside the tray, all eight corners, settling and absence of forbidden contacts. Ambiguity, loss of the tag and unexpected objects stop the trial.

Add `--provider subscription` to a **single** tray or fixed retention run to test real model programs. Recognition is a separate, non-actuating image test, not permission to grasp. Its default is offline (renders inputs only); explicitly passing `--provider subscription --first 60 --screens 20` uses 20 live requests on 200 opportunities. Phase 1 household navigation, loss recovery and skill release are not qualified.

## Use the signed-in ChatGPT subscription

This optional provider uses the public `@earendil-works/pi-ai` library (pinned to `1.10.0`) and its `openai-codex` provider. It needs Node.js ≥22.19 and npm in addition to the Python setup above. No coding agent or API key is needed. From `software/models/astra_amp` on the Linux desktop:

```sh
npm ci --ignore-scripts
.venv/bin/python -m pytest -q tests/test_subscription.py
```

The tests exercise the installed library with a mock browser callback, token exchange, refresh and model transport. Without Node and the npm install, the optional integration tests skip; the default mock provider needs neither.

**Sign in explicitly** in a private terminal. Run the following command, open its `auth.openai.com` link in a browser on the same desktop, and sign in with an eligible ChatGPT account. The browser returns to the local callback on port 1455. Leave that port free. Don't share the sign-in link or paste any tokens.

```sh
.venv/bin/python -m astra_amp.subscription login
.venv/bin/python -m astra_amp.subscription check
```

`login` creates TidyBot's own OAuth file `~/.tidybot-subscription/chatgpt.json` (directory mode `0700`, file `0600`). Never copy credentials from another app. `check` verifies the local file and model catalog without refreshing or contacting OpenAI; it does **not** confirm account access to `gpt-6.3-astra`. The bridge refreshes as needed during live requests. Run one subscription client at a time. If refresh fails, sign in again. To forget the local login, stop all clients and delete the file; this does not revoke the account grant.

**Live requests use subscription quota.** Start with a no-motion smoke test. Run a trial only after reviewing the smoke result.

```sh
.venv/bin/tidybot smoke --provider subscription --geometry cad
.venv/bin/tidybot run --provider subscription --geometry cad --seed 0
# Only for an intentional ten-episode campaign after reviewing one trace:
.venv/bin/tidybot run --provider subscription --geometry cad --suite parked --out ../../runs/astra_amp/live-ten
.venv/bin/python tools/audit.py ../../runs/astra_amp/live-ten
.venv/bin/python tools/render_trace.py ../../runs/astra_amp/live-ten/0 --speed 2
```

`subscription.mjs` limits credentials to the trusted Node process. No secret is copied to the worker, prompt or run directory. Each manipulation request sends compact measurements, past calls and matching results, plus the two current simulated images. Only the four manipulation tools are available. Smoke allows image inspection and reporting only. No API-key fallback, shell or project tools. The same 120 s / 12 turn limits apply per episode; a provider failure stops the suite without reissuing motion. Historical results retain their original model IDs.

## What runs

- `model.py`, `kinematics.py`: SI coordinates from the shoulder projection, x forward, y left, z up. Nominal dimensions derived from `hardware/tools/params.py` and the reference mechanism export, not loaded from the working hardware tree. Shoulder height 141.2 mm; planar link vectors (28,112.5701) and (134.9,5.2) mm. No pan. Wheel radius 37.25 mm, track 135 mm; axle 30 mm behind the shoulder.
- FK and IK target the **fixed inner pad center**, not the center of the gap. In the tool plane the fixed pad is at (154, −8) mm from wrist flex. The moving jaw pivots at (84.5, 21.09) mm and opens toward +x when pointed down at zero roll. `scene.jaws()` reports `fixed`, `moving`, their midpoint `center`, and `width` (nominal gap in metres). The gap varies nonlinearly with angle; `plan.aperture` accepts 6–85 mm. Positive roll turns about tool −X and changes the lateral pad offset. The simulated stow pose folds the arm back to keep the open hand inside the navigation envelope.
- `sim.py`, `perception.py`: separate bench stand or free chassis with two wheels, front caster and rear anti-tip proxy. 1 kHz contact dynamics, 50 Hz controller, gravity compensation and torque checks. Scored runs continue through model and worker waits. Ideal synchronized 320×240 front RGB-D and wrist RGB, 65° vertical field of view. Nominal wrist PCB lens datum (60.634, 67.824, 5.808) mm in the tool frame, looking along (0.906, −0.423, −0.021). The camera basis follows the full zero-pose `frames.json` chain through `gripper_link`, not the differently oriented MuJoCo body. This mechanical datum is not an optical calibration. The **virtual** front camera remains at (57,1.34,66) mm, tilted down 0.17953 rad, with a 33 mm near clip in `full` to see past the shell. This is not the level Gemini mount; floor-level block visibility and navigation results do not transfer to the hardware. Robot-only depth mask, floor height estimate, voxel components, sparse points and projected jaw markers. No wrist depth. No weld, teleportation or scripted force on the object in a scored run.
- `worker.py`, `runner.py`: a new unprivileged namespace and read-only Python/NumPy runtime per proposal. No repository, simulator, devices, environment secrets or network. A syscall allowlist applies before reading source; no file opens, fork or exec. No writable scratch. CPU 2 s, wall 3 s or remaining deadline, address space 384 MiB, 8 KiB output. JSON only. Isolation tests are not a security certification.
- `pi_session.py` links the Pi SDK to fresh observations and tool results. `session.py`, `validate.py`: host-owned binding, fresh pose/scene check and 5 ms swept checks in a separate collision model. Only instrumented, surveyed fixtures are supported. The worker never receives simulator handles, world state, score or seed. A blocked jaw, front height change and wrist color support a hold estimate; only the evaluator decides the outcome.
- `grade.py`: a free 30 mm cube, varied 21–32 g mass and pad friction. Green zone centered at (131,0) mm, 52×62 mm. Requires both pads for a continuous ≥30 mm lift for ≥2 s, release, all eight corners in bounds, 200 ms settled on the floor, and no drop, forbidden contact or instability. `tests/test_physics.py` includes separate seated lift, turn and induced loss controls.

Dimensions describe a **simulation proxy**, not a calibrated bench. The stand, optical extrinsics, field of view, jaw contact shapes, payloads, inertias, torque limits, friction, feedforward and drive gains are assumptions. Clean rendered depth, a level surveyed plane and small lateral offsets simplify perception. Validation does not certify arbitrary clutter, unknown rooms, people, or real motion.

## Separate API-key Responses path (unverified live)

`provider.py` pins `gpt-6.3-astra`. Preflight checks the SDK interface locally, **not** account access, pricing or tool compatibility. A live request sends simulated images and measurements to OpenAI. Do not run until model access, a finite campaign cap and conservative billing bounds have been independently verified. Supply `OPENAI_API_KEY` through the local environment, never an argument. The last three arguments below are upper bounds on USD per million input/output tokens (include images, reasoning and context tiers) and maximum model input tokens. No built-in price assumptions. Incorrect bounds invalidate the spend guard.

```sh
.venv/bin/tidybot smoke --provider openai --allow-paid \
  --budget-usd "${SMOKE_CAP:?}" --verified-pricing "${INPUT_RATE:?}" "${OUTPUT_RATE:?}" "${MAX_CONTEXT:?}"
```

Smoke forces image inspection followed by a tool result and completion, without motion. After review, use `run` in place of `smoke` with a separate cap for **one** block trial. Only after reviewing its trace should `run --suite parked` be considered, with its own campaign cap. A request reserves the full input bound plus 2,048 output tokens before sending; unknown usage keeps the reservation. At most 12 turns, 2 proposal retries, 8 steps and 4 s per segment, 120 s per trial. No automated paid escalation, SDK retries, hardware or mock fallback.
