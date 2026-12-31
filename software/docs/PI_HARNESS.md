# Pi agent harness: run and verify

**Setting up a physical robot?** Use the [Raspberry Pi 5 setup guide](../robot/README.md). The recommended operator is a private **Pi Roam SSH session** with OpenAI `gpt-6.3-astra`, alongside Studio. Its tools run with the SSH account’s permissions. The monitoring service does not need a model or a Roam installation. Do not enable the simulation relay or copy provider credentials to the Pi for this setup.

This page covers the **standalone Pi SDK** (`@earendil-works/pi-coding-agent`) used by the desktop simulator and the separate optional onboard inspection path. Its tool restrictions below apply to those SDK sessions, **not** to the native Roam SSH session. Simulation does not require a Raspberry Pi, an SSH tunnel or a hardware service.

## One harness, different tools

`software/robot/harness.mjs` opens one in-memory Pi session per episode with a fixed model, explicit system prompt and checked tool allowlist. It disables coding tools, local context files, extensions, templates, skills, automatic compaction, cache warming and agent retries. Model output is never a device command.

| Entry point | Tools | Who executes |
|---|---|---|
| `software/robot/server.mjs` on Raspberry Pi OS | `robot_status`; `propose_test` only for an explicit test request | A separate foreground stand supervisor accepts at most one matching, human-confirmed test. No base driving or arm commands. |
| `software/robot/simulation.mjs` on the desktop | `inspect_view`, `run_program`, `report_complete`, `give_up` | `astra_amp/session.py` owns MuJoCo and sends results back to the same Pi session. Python proposals must pass the existing isolated worker and fresh-scene validator. Only the independent grader determines success. |
| Simulation smoke | Wrist inspection, then a report, one tool per turn | No movement. A completed smoke is **not** a successful pickup. |

A desktop trial starts a fresh Node child with a private working directory and minimal environment. It exchanges typed JSON messages with Python over pipes. The current front and wrist snapshots, measurements and previous tool results are model inputs; past images are omitted. The host enforces a 120 s maximum, 12 turns, one call per turn and no repeated call IDs. Rejecting a program does not execute it. The simulator kills the child at termination, including on cancellation. Run manifests include hashes of the Pi harness, simulation adapter, npm lockfile, Python sources and prompt.

## Desktop prerequisites

From the checkout root on Linux x86-64, use Node >=22.19, npm and the [simulator prerequisites](../models/astra_amp/README.md#run-from-softwaremodelsastra_amp). Install the robot package dependencies **without** installing the Raspberry Pi service:

```sh
(cd software/robot && npm ci --ignore-scripts && npm test)
(cd software/models/astra_amp && uv sync --frozen && .venv/bin/tidybot preflight --geometry cad)
```

### A. OpenAI via the Roam session (live-tested)

1. Install the folder `software/roam/tidybot-studio` from Roam's Plugins page on the simulator host. The pinned Roam test package requires Node 26.15.1 or newer. Install the test dependencies with `(cd software/roam/tidybot-studio && npm ci --ignore-scripts)` and have Chrome/Chromium available. Check the session has an authorized **OpenAI** provider offering `gpt-6.3-astra`. Use a trusted checkout. Do not copy any credential from Roam.
2. Open **Home → TidyBot Studio → Simulation** as an owner. The app reads `~/.local/state/tidybot/sim.json`. Run only one publisher per account. The joint sample expires in two seconds; the images are decision snapshots with separate ages, not continuous video. Hardware controls never appear in this view.
3. **Explicitly authorize model usage.** On new installs, `turn` is off by default. Enable `turn` for **TidyBot simulation** only in the intended session (an administrator can ask the agent to create a session override via `tidybot__studio__simulation__make({disabled: []})`, or use `tidybot__studio__simulation__switch` on an existing override). Ask the agent in a Roam coding session at the checkout root to review [the Code Mode helper](../roam/pi-sim.js) and run `simulate('smoke')` in Code Mode with a 150 s timeout, returning its result. This is an agent script, not a standalone Node command. It starts the CLI with `--provider pi-roam --publish --geometry cad --out <new run>`, forwards turns, runs a Chrome integration test and replays the trace. A CLI started alone with `pi-roam` waits for a relay and then times out. Inspect the smoke result before separately authorizing `simulate('run')` for one scored trial.
4. The plugin's `tidybot__studio__simulation__turn` tool makes **one billable request** through the session's own OpenAI model provider. The tool has no machine or robot access. It cannot start a run or execute a returned tool. The Code Mode helper uses the session's ordinary coding tools to relay private `.pi-exchange` files. Each request is published atomically, split into 40,000-character pieces; the reply is published by rename. Stop on provider errors; don't retry a paid request automatically. The exchange is removed on exit. Disable `turn` on the session override when finished. Existing installations retain their switches.

Usage is counted by the session. The summary's `usd_reserved_or_used` is **only** the standalone API-key budget counter; zero there does not mean a Roam call was free. For a local dollar cap use B instead. The robot never needs session credentials.

### B. Standalone Pi with an OpenAI API key

Set `OPENAI_API_KEY` privately in the desktop environment. Verify account access and conservative [pricing bounds](../models/astra_amp/README.md#separate-api-key-responses-path-unverified-live) first. `INPUT_RATE` and `OUTPUT_RATE` are upper bounds in USD per million tokens including image, cache and context tiers; `MAX_CONTEXT` bounds input tokens per turn. Output reservation is 2,048 tokens per call. A missing flag, unsupported key or exhausted budget stops the run. No key is passed to generated Python. The direct transport was exercised with an intercepted Responses fixture; the live validation below used A.

```sh
cd software/models/astra_amp
.venv/bin/tidybot smoke --provider pi --geometry cad --allow-paid --publish \
  --budget-usd "${SMOKE_CAP:?}" --verified-pricing "${INPUT_RATE:?}" "${OUTPUT_RATE:?}" "${MAX_CONTEXT:?}"
# After reviewing the smoke result, separately authorize one trial:
.venv/bin/tidybot run --provider pi --geometry cad --allow-paid --publish \
  --budget-usd "${TRIAL_CAP:?}" --verified-pricing "${INPUT_RATE:?}" "${OUTPUT_RATE:?}" "${MAX_CONTEXT:?}"
```

`mock` remains the offline CLI default. `subscription` (the TidyBot OAuth bridge) and `openai` (direct Python Responses) remain separate comparison paths, not aliases for Pi. One failure never switches providers or backends.

## Archived live verification record

These trials used a different gripper. They are not results for the SO-101 follower or compatible with its active simulation profile. Use the archived build for those replays.

Desktop, `gpt-6.3-astra` via Roam OpenAI, Pi SDK 1.12.0, MuJoCo 3.17.0, `fixed` CAD bench, `elrobot-cad-v1`, development seed 0. No physical devices or robot commands. These are integration results, not a campaign or a success-rate estimate.

| Check | Observation |
|---|---|
| `pi-smoke-01` | Two live requests, `inspect_view(wrist)` → `report_complete`. No program or motion. |
| `pi-cad-live-01` | Six live requests in 49.64 s. Five programs and a final report. Zero rejections, zero missed ticks. |
| First trial score | First attempt: lifted 45.91 mm, held 21.872 s including model waits, released inside target, no drop, instability or forbidden contact. |
| Packaged helper | `pi-smoke-20261229T093218750938136` passed in two turns. `pi-run-20261229T093828644668962` then took 40.37 s, four programs and a final report. No rejections or missed ticks. |
| Repeat trial score | First attempt: lifted 43.24 mm, held 15.228 s, released inside target, no drop, instability or forbidden contact. |
| Replay | Both scored trials reproduced their successful physics verdict with maximum joint error 0.0. |
| Roam browser | Chrome mounted the Studio app as owner on a Roam test server during both scored trials. Verified live model and transport, advancing sample sequence, both 320×240 images decoded and no hardware stop button in simulation. |

For new SO-101 trials, artifacts stay local under `software/runs/astra_amp/<run>/`. Inspect `manifest.json`, `summary.json`, `tools.json` and `evaluator.json`. From `software/models/astra_amp`, replay with `.venv/bin/python -m astra_amp.replay ../../runs/astra_amp/<run>`. This rechecks the recorded inputs, not saved Python. For the same read-only 3D replay and debugger in Roam, use `.venv/bin/tidybot-studio --roam` and open [Studio workspace → Run history](../roam/tidybot-studio/README.md#open-the-full-workspace). Omit `--roam` for the standalone browser. See the [Pi installation and commissioning guide](../robot/README.md) for the independent physical setup.
