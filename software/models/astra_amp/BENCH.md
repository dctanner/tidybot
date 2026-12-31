# TidyBot USB bench · read-only commissioning

**This software cannot enable torque or drive the arm.** `preflight` only lists hardware. The separate calibration tool can open explicitly selected cameras and read the five servos. It creates a candidate calibration and a measured-pose CAD rendering, not permission for motion. No wheels or Pi are involved. The movement release gates in `../../docs/ASTRA_MANIPULATION_PLAN.md` are still open.

The stock SO-ARM101 hand has a fixed finger and one hinged jaw. Measure fresh encoder references, wrist calibration and jaw gaps on this assembly. Only schema 3 candidate profiles are accepted; earlier profiles are incompatible. Calibrate the actual front camera; the simulator uses a virtual downward view rather than the level hardware mount.

For the Raspberry Pi 5 installation and Roam console, use the [robot guide](../../robot/README.md) instead. The Pi’s one-sheet `TidyBot-book-A4.pdf` target stands vertically for a local preview alignment only. Do not substitute it for this surveyed floor/upright fixture or its multi-view lens measurements. This USB workflow does not start a Pi agent or grant motion permissions.

## 1. Make the target

Use `calibration/TidyBot-grid-A4.pdf`, not a screenshot. Print single-sided A4 portrait on matte stock at **actual size / 100%**, with scaling, borderless expansion and fit disabled. Check **each** 100 mm bar with a ruler (99.5–100.5 mm). Confirm the dotted rectangle measures 190 × 144 mm on both axes. Reprint if distorted. Trim the dotted borders, keep the two identifiers on the backs, and bond each sheet to a rigid flat surface. No glossy tape on the grid. The panel pitch is 22 mm, marker size 16 mm. Floor marker IDs are 0–47; upright IDs are 100–147.

- Face the robot toward the upright panel. The top edge of the floor print touches the bottom of the upright print. Match their midpoints. Keep the **printed surfaces** perpendicular with no gap or overlap. Use a square to check. A square box or bookend with a rigid backing works; a printed stand is optional. Keep braces behind the upright panel. Do not let the stand lift the floor sheet.
- The seam runs left–right. Its midpoint belongs on the gripper's zero-roll centreline, nominally **285 mm forward of the vertical projection of the shoulder axis** (not the camera, nose or edge of a clamp). The floor print then spans x = 141–285 mm; the upright print spans z = 0–144 mm. Survey the distance to the actual printed corner, in metres. The printed floor is z = 0. Keep the shoulder axis at the modeled 141.2 mm above it. A different mount height needs a revised model; do not compensate by guessing encoder offsets.
- The fixture must not move during arm calibration. The algorithm assumes the surveyed board position and zero yaw. It cannot certify a misplaced grid, and it cannot separate unknown roll zero from camera roll. Establish the roll index independently. Keep the full arm clear of the upright target at every pose.

## 2. Prepare this desktop

Run from `software/models/astra_amp/`. The optional [Orbbec v2 SDK](https://github.com/orbbec/pyorbbecsdk) is installed with the `bench` extra. Use the direct USB data interface for the STS3215 chain, not the wheel controller. USB is not the arm power supply. Before powering anything, secure the arm and the load, verify power isolation/current limiting and an independent stop, and ensure a qualified person can keep torque disabled. Never force a powered joint. Do not connect live motion just because a check passes.

```sh
uv sync --frozen --extra bench
.venv/bin/tidybot preflight --backend bench
mkdir -p -m 700 ../../runs/astra_amp/my-bench
cd ../../runs/astra_amp/my-bench
cp ../../../models/astra_amp/calibration/bench.example.json devices.json
CAL=../../../models/astra_amp/.venv/bin/tidybot-calibrate
```

Preflight exits nonzero for missing device classes. A device listing is **not** a verified binding. Identify each cable by unplugging and reconnecting it with the arm safely isolated. Do not assume `/dev/video0` is the wrist camera. Set `wrist` to its complete `/dev/v4l/by-id/...-video-index0` capture alias, `arm` to its `/dev/serial/by-id/...` alias, and `gemini_serial` to the exact Gemini 335 serial. If a device lacks a unique identity or permissions, stop and resolve that before binding. Do not use generic device permissions or run as root. Set `seam_m`, `scale_mm` and `square_checked` from the measurements above. Use a new session directory if the fixture, optics, camera modes, cables or zero references change.

## 3. Camera-only tests

These stages need only the selected camera. Check focus at the operating distance first and lock it. **Do not move the camera mount**. Temporarily use the flat FLOOR print as a hand-held calibration board. Present it at multiple distances, toward all four corners of the image, and tilted in both axes. Keep the board still before typing `capture`. Collect at least 12 distinct accepted views per camera, then `finish`. The mode can be resumed from disk. Failed captures remain local as `rejected.npz` if acquired.

```sh
$CAL guide --config devices.json --stage front --out session
$CAL guide --config devices.json --stage wrist --out session
```

The expected modes are Gemini 1280×720 MJPG plus 640×480 Y16, software-aligned to color, and wrist UVC 1920×1080 MJPG, requested at 30 Hz. These modes have not yet been verified on this hardware. No silent fallback to another camera or resolution. Check that paired color/depth images and the wrist view actually show the intended field before proceeding. The timestamp check for the wrist is a **host receipt** bound, not a synchronized exposure guarantee. These captures are for a stationary bench only.

## 4. Read-only encoder and gap measurements

Have the arm supported with torque known off, an independently verified 1 Mbaud direct interface and IDs 1–5 in order: shoulder lift, elbow, wrist flex, roll, gripper. Only then set `torque_off_confirmed` true. Each read sends only the register-read instruction for torque status and present position. A torque-on reply, missing ID, short packet, fault or bad checksum aborts; the software does not clear or change any setting.

```sh
$CAL ticks --config devices.json --out reference-01
```

Use new output names for subsequent readings. Populate the five `zero_ticks` and `directions` (each +1 or −1) from independent reference positions and the CAD joint conventions. A convenient zero reference is not necessarily raw 2048. The nominal conversion is signed wrapped displacement from the reference × 2π/4096. Verify one joint at a time, **manually, supported and torque-free**. Do not guess a sign or use end stops as a reference. The solver estimates small residual offsets only. With these values set, `ticks` also prints nominal angles. At three or more stationary openings, measure the inner gap at the center of the pads (6–85 mm) with calipers. Enter `jaw_samples` as a list of pairs `[nominal_gripper_radians, measured_gap_metres]`, covering at least 25 mm of gap variation. This fits a jaw zero against the nominal aperture curve; a >2 mm discrepancy is rejected.

## 5. Interactive calibration and independent check

Restore the surveyed corner. Prepare at least ten **distinct, safely supported, stationary poses** showing both faces in both cameras. Three tags per face per view is the minimum. Keep hands clear of the images. Vary shoulder, elbow, flex and roll without reaching stops or approaching the board. Minimum training spans are 0.22, 0.28, 0.20 and 0.55 rad respectively. Reserve the last two poses for validation. Do not proceed if the arm cannot be supported safely. Each capture uses a bounded child process and brackets camera capture with encoder checks.

```sh
$CAL guide --config devices.json --stage pose --out session --coach subscription
# Or omit --coach subscription for fully local prompts.
$CAL solve --config devices.json --out session
# At another independent, supported pose; replace HASH with the printed suffix:
$CAL check --config devices.json --candidate session/candidate-HASH.json --out unseen-01
```

For `--coach subscription`, [sign in to ChatGPT with TidyBot](README.md#use-the-signed-in-chatgpt-subscription) first. Astra uses subscription quota to select the next measurement prompt from a fixed list. Only accepted pose count, marker counts and joint spans leave the computer. No USB images, serial numbers, arbitrary code, register access or movement tools are sent to Astra. Fitting, validation and rejection remain local. One coach request per accepted pose, up to 20 per invocation. If the coach fails, resume without it.

The solver estimates camera intrinsics, front-to-base, wrist-to-tool and three positioning offsets, checks independent depth coordinates and board-plane wrist rays (p95 ≤5 mm), and requires p95 reprojection ≤2.5 px in both cameras. It rejects poor coverage, bad scale, invalid depths, ill conditioning, large offsets and changed identity. `check` writes local camera overlays and paired CAD renders under `unseen-01/overlays/`. Green dots should agree with marker corners. Cyan marks the fixed pad; yellow marks the hinged moving pad. At zero pitch and roll the moving jaw opens upward. Verify the actual contact faces by eye and measure any discrepancy. The solver cannot infer fingertip flex, backlash, slip, arm load or true servo torque from camera reprojection. A candidate is not automatically installed.

## Offline rehearsal

From `software/models/astra_amp/`, run `.venv/bin/tidybot-calibrate demo --out ../../runs/astra_amp/grid-rehearsal` (optionally add `--coach subscription`). This renders both targets with the actual CAD arm at independent poses, perturbs camera mounts and encoder readings, and estimates a simulation-only profile. It needs no USB devices. Do not copy its offsets onto hardware.


## Fixed-sheet automatic wrist experiment (simulation only)

From `software/models/astra_amp/`, `MUJOCO_GL=egl .venv/bin/python -m astra_amp.book_sim` runs a separate, fixed-base MuJoCo experiment. A single uncut A4 target stays 600 mm ahead of the shoulder. Before any movement the simulation checks the front view and estimated placement against the nominal mount. It rechecks alignment at every observation. Simulated position actuators move the CAD arm between 12 views. Only the initial pose is set directly. The simulation stops on contact, tracking, torque, settling, detection or fit failures. The first ten settled observations fit a wrist-to-tool transform and three joint offsets. Two independent poses check reprojection, RGB-D and intersections with the two angled paper faces.

The simulator knows its intrinsics, jaw gauges and roll index, uses a fixed stand, and does not model all hardware, electrical or wiring hazards. This is **not** the surveyed floor/upright USB bench procedure above. Its results are diagnostic statistics, not a profile, a Pi setup record or a trajectory to send to hardware.

To refresh the read-only Studio replay from the same simulation, use `MUJOCO_GL=egl .venv/bin/python -m tools.render_camera_session` in this directory. It renders the external, front and hand views at each settled pose into `software/roam/tidybot-studio/camera-session.webp` only after validation. Keep the displayed error summary in `software/roam/tidybot-studio/guide.tsx` in sync with the reported statistics.
