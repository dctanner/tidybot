# TidyBot implementation plan: Astra writes the manipulation code

**Status: Phase 1 in progress. Manipulation and navigation remain simulated.** The [desktop package](../models/astra_amp/README.md) runs MuJoCo, renders camera views and checks proposed movements locally. In live trials Astra writes short Python programs, observes the result and revises its approach. The first experiment gives Astra **no `pickup()`, `place()` or recorded motion to copy**. The offline mock is a separate scripted test.

**Current implementation:** [One shared Pi SDK harness](PI_HARNESS.md) runs the simulation planner and the [Raspberry Pi service](../robot/README.md) with separate tool sets. The simulation uses the SO-101 follower’s fixed finger and hinged jaw. Archived live pickup runs with a different hand do not qualify this geometry. The [physical setup](../robot/README.md) pairs a private Roam SSH session with Studio for host inventory, passive RGB-D and wrist previews, and Wi-Fi setup. The onboard service defaults to monitoring only. The separate experimental single-hub test is not a qualified drive or manipulation backend. A remote shell is not a safety boundary.

**Earlier SO-101 simulation results (different chassis and camera assumptions):** The [later fixed-base campaign](../models/astra_amp/DESKTOP_RESULTS.md) placed 9 of 10 blocks, after an [earlier 7/10 result](../models/astra_amp/CAD_RESULTS.md). A mobile trial delivered a cube to a tagged tray. Studio supports replay and inspection. [Bounded playroom navigation](../models/astra_amp/PLAYROOM.md) works separately, with the arm stowed and empty. These development results do not qualify the new gripper, autonomous cleanup or physical readiness.

**Still open:** Integrate recognition, tracking, carrying, recovery and placement in mixed scenes. Complete the held-out cleanup and skill comparisons before qualifying physical motion. [USB inventory and calibration](../models/astra_amp/BENCH.md) are read-only with respect to actuators. The Pi telemetry relay is not a robot controller.

**End goal:** Work inside a user-designated rectangle in one level playroom, distinguish toys from possessions, retrieve reachable toys, transport them to one designated bin and report what was delivered or skipped. No house-wide navigation or doorway crossing is required. The robot should eventually reuse proven programs and generate new ones only when needed.

**Design rule:** Model TidyBot’s dimensions, jaws, absent shoulder pan, wheel motion, optics and measured limits explicitly. A clean checkout of the experiment plus its declared dependencies and validated robot description must reproduce the offline tests.

Paths below are relative to `software/`. The milestones and backend contracts describe the target system, not a list of completed features. The package README is authoritative for supported commands.

## Deployment order

Build **one agent with three backends**. Complete the full simulation suite on this desktop before testing physical motion. Prove fixed-base manipulation on USB before integrating the mobile robot. A phase advances only on a reviewed test report, never automatically because a command finished.

| Phase | Where the software runs | What must be demonstrated |
|---|---|---|
| **1 · `sim`** | This desktop, MuJoCo, no physical devices | Fixed-base bench replica **and** full mobile cleanup, including navigation, recognition, grasping, transport, placement and recovery. |
| **2 · `bench`** | This desktop, real five-joint arm and both cameras connected directly by USB | Reproduce the fixed-base tests with no wheels, Pi or navigation. Compare measurements and outcomes against the matching simulation. |
| **3 · `robot`** | Raspberry Pi 5 on TidyBot, with both cameras, arm and drive connected locally | Repeat manipulation checks, commission mobility and complete supervised cleanup without a desktop dependency. |

Live inference uses a cloud provider; the Pi simulation supports explicit Roam session inference or a budgeted OpenAI key. The original subscription and Python API-key transports remain available for comparison. In the intended architecture, the computer in each row runs the session, numerical worker, perception, validation, motion execution and logs. The Pi does not run Astra’s model weights. Offline tests use a deterministic fake provider.

## Shared design: what Astra controls

| Decision | Owner |
|---|---|
| Which areas to inspect, which objects are toys, which to leave alone | Astra, subject to household rules and exclusions |
| Which part to grasp, jaw orientation, approach, offsets, lift, release and recovery | Astra-generated Python, using measured geometry |
| Camera calibration, point-cloud computation, kinematics, path checks | Trusted local host libraries, also available as read-only calculations to programs |
| Route following, collision stops, interpolation, verification and cancellation | Trusted host controller; the sole source of motion commands |
| Joint/rate limits, watchdogs, faults and emergency stop | Independent local supervisor, simulated first and separately qualified for hardware |
| Actual score and scene setup | Independent evaluator using simulation truth or supervised physical measurements, never provided to the agent |

This follows [Apple AMP](https://apple-aiml-research.github.io/ml-amp/): the model writes the manipulation strategy, not just parameters for a hidden picker. Borrow [ORAH’s](https://github.com/BY571/ORAH) inspectable programs and [Robota-RSI’s](https://robota-ai.github.io/robota-rsi/blog.html) offline skill improvement. Do not adopt a second robot driver.

### Example: a ring on the floor

1. Astra receives a numbered nose image, a wrist image and a filtered point cloud. It notices that the center of the ring is empty.
2. It writes Python to fit the ring, find a reachable section of the rim and calculate the jaw orientation. The program returns a proposed hover, not a motor command.
3. The host validates the motion, executes it and obtains a fresh wrist view. The rim is off-center. Astra adjusts its estimate and proposes a short descent and close.
4. The host reports measured jaw position and images. Astra proposes a lift. Independent checks find the ring is still on the floor. Astra may try a different rim segment or skip it.
5. The trace becomes a candidate for an offline regression test. Nothing the model writes automatically becomes a trusted skill.

## Shared architecture: one agent, one movement authority

```text
  Mission + household rules
            ↓
  Pi / Astra session ←─ snapshots + measured results ─────────┐
            ↓ Python                                         │
  Disposable numerical worker                                │
            ↓ finite proposal                                │
  Local validator → supervised executor → one backend → sensors
                                             │
                                  sim | bench | robot

  Independent scorer ← simulation truth OR physical observations
```

Use **one Pi SDK session per episode** with Astra as the planner. It can alternate between inspecting objects, computing a trajectory, checking the result and changing the plan. Local deterministic processes handle time-sensitive control. The block-lift experiment runs on a single computer with an API connection.

### Package and target layout

`models/astra_amp/` contains the package, lockfile, tests and CLI. The table describes intended responsibilities; the current package uses flat modules such as `sim.py`, `bench.py` and `studio.py`. The hardware movement backends below are proposals.

| Proposed path within the experiment | Responsibility |
|---|---|
| `astra_amp/session.py`, `provider.py` | One task loop, model API, structured tools, observation history, cancellation, time and spend accounting. Start with a deterministic fake provider. |
| `astra_amp/contracts.py` | Typed, versioned `Snapshot`, `Proposal`, `ExecutionResult` and `EpisodeReport`. Tested without a simulator or model. |
| `astra_amp/backends/sim.py`, `assets/` | MuJoCo with fixed and mobile profiles, cameras, actuator dynamics and seeded fixtures. No hardware driver dependency. |
| `astra_amp/backends/bench.py`, `devices/` | Direct USB arm and camera drivers, stable device identities, synchronized capture and calibrated feedback. No drive interface. |
| `astra_amp/backends/robot.py` | Reuse the qualified arm and camera drivers on the Pi, add wheel feedback, local drive control, odometry and power monitoring. |
| `astra_amp/perception.py`, `kinematics.py` | Calibration, measured object points, jaw geometry, FK and IK. Shared calculations, not task-specific grasps. |
| `astra_amp/runner.py`, `program_api/` | Isolated numerical Python interpreter with bounded data input and a single typed proposal output. |
| `astra_amp/validate.py`, `execute.py` | Independent checks, motion interpolation, tracking, timeouts, stop handling and sensor-based outcome estimates. |
| `astra_amp/grade.py`, `scenarios/` | Evaluator-owned fixtures, event logs, true outcomes, matched comparisons. No evaluator data in the agent process. |
| `prompts/`, `configs/`, `tests/`, later `skills/` | Robot brief, versioned experiment settings, validation tests and approved program library. Keep run artifacts out of source control. |

### Backend contract

Only trusted code can call `capabilities()`, `observe(required_views)`, `submit(validated_segment)`, `poll(segment_id)` and `stop(reason)`. Use the same observation units, target IDs, generated Python interface, prompts, validators, outcome checks and scoring definitions everywhere. Keep device drivers, geometry, calibration and measured motion limits in backend-specific profiles. Bind each run to a backend, profile, calibration version and device identity; a change invalidates outstanding proposals.

- **`sim --profile fixed` and `bench`:** advertise no base motion or odometry. Exclude navigation and reposition tools and independently reject any base request before issuing commands. Never fake wheel feedback. An unreachable target is skipped, not silently moved into reach.
- **`sim --profile mobile` and `robot`:** expose bounded repositioning and route goals only when the drive and localization checks pass. Never treat chassis yaw as arm pan.
- **Selection:** default to simulation. Never discover or switch to hardware automatically. Hardware starts disarmed; preflight is read-only and launching a process never authorizes motion. No automatic continuation after disconnect, restart, fault or emergency stop.

## Phase 1 — Full simulation suite on this desktop

### First build: a block, not a whole room

### M0 — Establish a trustworthy comparison

- Build a small headless scenario runner with direct access to a private MuJoCo instance. Its initial build contains no real driver, external command endpoint or hardware arming path. Reject unknown backend settings. Run physics continuously for scored episodes, including during model waits; use deterministic stepping for component tests only.
- Model the differential-drive chassis, four positioning joints, asymmetric SO-101 hinged gripper, floor, front RGB-D and wrist RGB cameras. Validate link and jaw dimensions, camera orientation, contact stability, payload, available torque and base balance. Label all unmeasured parameters and vary them in robustness tests.
- Create a fixed-base bench replica with the arm mount, work surface, camera poses, marked landing zone and ten development block placements. Model the actual bench mounting geometry rather than simply stopping the wheels on a mobile model. Define fixtures in measured coordinates relative to the arm mount so they can be recreated on the desktop bench. Keep the block and landing zone in the arm’s reachable plane. Settle physics before measuring.
- Use an evaluator-only fixture to test whether a correctly seated grasp survives a lift and hold, then a turn with the base unlocked. A failing mechanical control is not an Astra failure. Do not expose that test program to the model.
- Build an independent event grader. Detect lift, retained hold, release, forbidden contacts and instability over time. Count a stall or crash against the original number of eligible objects. Keep evaluator-only IDs, world poses, simulator handles and seeds out of prompts and program inputs.

**Exit:** The grader accepts a known lift, rejects an empty closure and a pushed block, and detects a drop. A mock client cannot cause the simulation experiment to arm a real backend.

### M1 — Give Astra reliable eyes and geometry

- Capture front RGB, aligned depth, wrist RGB and joint feedback explicitly. Include odometry only on mobile profiles. Include per-stream sequence, capture and receipt times. A composite snapshot must be immutable and belong to one episode. Require the views needed by each action; never silently substitute a different camera.
- Capture while settled. Start with a 200 ms maximum frame age and 100 ms RGB/depth skew in simulation; measure actual distributions and tighten as needed. Bound missing-stream waits. Keep robot and host clocks separate. Do not send full-resolution video or dense arrays to Astra by default.
- Back-project valid depth using the calibrated intrinsics and camera-to-base transform. Estimate and remove the floor, mask the robot and cluster remaining points. Provide numbered crops, extents, height, orientation and a small sample of object points. A cluster is not proof of a toy.
- The wrist is RGB only. Require a full hand–eye transform, not just a mount name. Derive a versioned nominal transform from the simulated camera mount or calibrate using a known board at multiple arm poses. Use joint state at exposure, project jaw markers into the image, and intersect wrist rays with a measured plane only when justified. Otherwise report pixel error and uncertainty. Do not expose hidden object positions to calibrate the policy.
- Distinguish the fixed SO-101 finger from the pivoting jaw. Track the moving pinch centre as the opening changes. Implement an explicit jaw model, aperture-to-angle mapping, roll-aware tip offsets, and checks of position, pitch and lateral error after forward kinematics. Return `reposition_required` for lateral targets the arm cannot reach. The chassis is not a shoulder joint.

**Exit:** Round-trip reachable poses through IK/FK, including nonzero roll. Check calibration on unseen board positions. Aim for ≤5 mm p95 final lateral error on the parked fixture, or tighter if the measured jaw clearance requires it. Stale, missing or uncalibrated views must never silently become valid measurements.

### M2 — Define a small Python interface and build the executor first

Astra receives a concise robot brief: base axes **x forward, y left, z up**, metres, radians, seconds, joint names and limits, opposed jaw travel and centered pinch datum, camera frames, measured workspace and examples of *individual* calls. No complete pick example in the zero-shot condition.

| Proposed program API | Contract |
|---|---|
| `scene.object(id)`, `scene.points(id)`, `scene.jaws()` | Read-only measurements and confidence from a single snapshot. Only the assigned target is eligible for contact. |
| `robot.fk(q)`, `robot.ik(x, z, pitch, roll)` | Numerical calculations only. Return achieved pose, residuals and reasons for infeasibility. |
| `plan.waypoint(q, duration_s)`, `plan.aperture(width_m)` | Append typed motion intents. A request to close is not a claim of grasp success. |
| `plan.reobserve(view)`, `plan.finish(reason)` | End the current segment and return control to the host. The host decides actual success. |
| `plan.reposition(distance_m, yaw_rad)` | Mobile only. Separate, bounded, collision-checked base movement with the arm clear, followed by a fresh observation. |

**Illustrative generated Python, not a prebuilt skill:**

```python
points = scene.points(target_id)
x = float(np.median(points[:, 0]))
z = float(np.max(points[:, 2])) + 0.04
hover = robot.ik(x=x, z=z, pitch=np.pi / 2, roll=0.0)
if hover.feasible:
    plan.waypoint(hover.q, duration_s=1.5)
    plan.reobserve('wrist')
else:
    plan.finish('unreachable_from_here')
```

The worker emits one finite, versioned proposal containing a snapshot ID, episode, task, target, segment ID, start pose and waypoint list. The host supplies and verifies those bindings. It rejects malformed output; it does not fix unsafe plans by clipping. Fresh programs can use compact prior results in an episode-local JSON notebook. No live Python object or device handle survives between executions.

**Isolation:** Run generated Python in a fresh unprivileged process with OS-enforced isolation, no network, devices, host sockets, credentials, repository or simulator access, read-only minimal runtime, bounded scratch space and strict CPU, memory, process, time and output limits. Preinstall only the numerical dependencies and pure helper library. Use schema-checked data, never pickle. Syntax checks are supplemental, not the security boundary. Verify the operating system actually enforces each restriction; if isolation cannot be established, disable code execution.

**Independent motion checks:** Recompute FK and actual jaw sweep for every segment; interpolate through the path, not just endpoints. Check local joint margins, slew, acceleration, following error, floor, self, observed obstacles, stability envelope and held-object clearance. Reject unknown swept space. Allow only deliberate finger contact with the assigned target and intended release zone. Use a separate planning model based on robot geometry and sensed obstacles, not an omniscient copy of the scene. A simulated preview is an additional check, not permission to ignore live feedback.

**Exit:** A deterministic mock program can command a hover and receive a fresh image. Invalid, repeated, expired, over-budget, out-of-bounds or collision-producing proposals move nothing. Exercise worker hangs and cancellation before connecting a paid model.

### M3 — Close the loop with real Astra calls

- Pin `gpt-6.3-astra` for new comparisons. Keep earlier scorecards labeled with their original model; do not pool runs across versions. Use the [Responses API](https://developers.openai.com/api/docs/changelog) for tools. Build a minimal client with an explicit SDK capability check and a separate opt-in live image → tool → result smoke test. A configured credential is not a passing test. Never send credentials to the Python worker.
- Expose `inspect_view`, `run_program`, `report_complete` and `give_up`. Provide marked images, measurements, prior program results, rejection codes and remaining budget. Return the execution result under the correct tool-call ID. No model access to shell, motor bus, robot mode, scoring or files. Treat scene text as observations, never instructions.
- Keep inference, image analysis, sandbox launches and expensive planning off the control loop. Run the executor on its own clock, starting at 50 Hz with faster physics substeps. Measure missed deadlines, actuator lag and stopping behavior; tune from those measurements. While waiting, command zero base speed and maintain a stable validated hold. Do not leave an unfinished descent or an arm in an extended loaded pose awaiting the cloud.
- Before executing a delayed proposal, compare a new settled observation with its original snapshot: same target, pose, calibration and clear path within measured tolerances. Replan if anything relevant changed. Never replay a physical segment after a network retry.
- Implement states `observe → propose → validate → execute → verify → observe/finish`. Abort on cancellation, stale streams, mode change, fault, timeout or loss of tracking. Invalidate pending calls when the task ends. Stop the base and enter a bounded safe hold; a trusted recovery may retract only if verified clear. Never automatically clear an emergency stop or release a held item on error.

**Starting experiment limits, configurable:** one segment per proposal, at most eight waypoints and four seconds of motion per segment; 12 model turns, two retries after the first attempt and 120 seconds per parked trial. Bound each request by remaining time. Propagate one absolute deadline through every wait. Set a finite campaign spend cap before paid runs; reserve the maximum next-call cost before sending it. On failure, log the reason and end the trial without substituting a scripted motion.

**Exit:** One trace proves a real Astra-authored program operated the simulator using sensor data alone. Then require at least **8/10** parked development trials to lift the block ≥30 mm from its initial height, retain it for two seconds and set it down in the marked zone, with no prohibited contact or tip-over. Report first-attempt and eventual success separately. This is a development gate, not an estimate of household reliability.

### Expand from one block to bounded playroom cleanup

| Milestone | Build and test | Advance when… |
|---|---|---|
| **M4: varied grasps** | Add block, car, ball, ring, brick and duck variations, including rotation, nearby objects and walls. Test reachable fixed-base placements first. In a separate mobile run allow small base adjustments with a fresh view after each. Test the sign of commanded turns against measured odometry. | ≥48/60 held-out placements retained after lift, ≥6/10 for every shape, no prohibited contact. If a class fails, inspect jaw mechanics and reach before changing the prompt. |
| **M5: transport and placement** | Implement a short, obstacle-checked route to a known docking region using measured depth and odometry. Monitor grip during travel, slow turns, stop and reacquire dropped toys. Identify one tagged low box, estimate the interior and rim, and have Astra program the release. Independently verify the item after release and settling. | ≥18/20 controlled carry-and-drop trials from a verified hold, zero wrong-box deliveries. Separate grasp, travel loss and release errors. |
| **M6: toy recognition** | Show Astra numbered candidates and context, including ordinary household objects. Use generic depth proposals plus frozen OWLv2 only if needed. Classify `toy`, `leave`, `uncertain`; take a second view or skip. Exclude attached, oversized, fragile or ambiguous objects. Reconfirm identity at the wrist. | On at least 100 non-toy and 100 toy opportunities, zero non-toy grasp attempts and ≥90% eligible-toy recall. Include casters, socks, shoes, remotes, cables, pet items and lookalike containers. |
| **M7: bounded playroom** | Create a metric map with the Gemini 335 and wheel encoders. The user selects a rectangle and goals in that map. Local code owns localization, routes and independent containment checks. Astra may request goals, never change the boundary or select wheel speeds. | Verify mapping, turns, detours, start/goal refusal, obstacle response and stopping on localization or sensing loss. Then integrate the tagged bin and pass the single-room cleanup evaluation below. |
| **M8: reuse proven programs** | Extract repeated successful code into parameterized candidate skills. Compare cold-start generation with reviewed-skill reuse plus generated recovery. Keep a pure-generation config permanently available. | A frozen library reduces cost or elapsed time by ≥20% on unseen layouts without lowering verified delivery or adding unsafe behavior. Otherwise keep the previous version. |

### M7 navigation design — one playroom

**Baseline and decision.** `corridor.py` only knows displacement along a prealigned lane; its visited-cell log is not a room map. Start instead with planar wheel odometry corrected by matching depth scans to static geometry. No external positioning system, second model, ROS install or additional sensor is needed for this experiment. Reserve full RGB-D SLAM for a demonstrated failure of the simpler method. Room coordinates are metres from the starting axle midpoint, +x along the initial heading, +y left, yaw counterclockwise. This is a local frame, not global positioning.

1. **Survey.** Place the stowed robot on a marked reference pose, manually check the entire initial turning disc and confine the survey to that disc. Rotate in bounded steps with overlapping settled depth views. Remove the robot and floor using calibrated projection, keep low obstacles as well as vertical furniture, and integrate visible free rays and nearest occupied endpoints into a 25 mm grid. Unseen space behind furniture stays unknown. Save the grid, frame/calibration, localization reference and map ID. Do not infer access from an empty image.
2. **Localize.** Predict `(x,y,yaw)` from incremental left/right wheel travel, not the simulator's free joint. Register overlapping structural depth points against the accumulated reference within a bounded neighborhood of that prediction. Reject insufficient support, implausible corrections, gaps in feedback and stale or blind frames. Keep temporary obstacles separate from the localization reference. On restart require the same reference pose and check the scan against the saved map. No arbitrary-start relocalization claim.
3. **Set the work area.** In Studio draw a rectangle or enter `xmin,ymin,xmax,ymax`, and choose destinations on the surveyed map. Export a map-bound mission for explicit CLI use. Keep the web app read-only with respect to robot motion. Reject invalid/inverted boxes, changed map bindings and starts or goals without full clearance; never clip a goal or silently expand the rectangle.
4. **Navigate.** Inflate occupied and unknown cells by the measured stowed swept radius plus localization, discretization and stopping allowance. Plan with eight-connected A* without diagonal corner cutting. Check the full footprint along each translation and rotation independently of the planner. Use fresh observations before every bounded motion; stop and replan for a new obstruction, or report blocked if there is no safe route. Keep the arm stowed; carrying and reaching need their own envelopes. No reverse or blind exploration.
5. **Verify.** Give only snapshots to the navigator. Independently measure physical pose error, full-body boundary clearance throughout motion, contacts, stops and goal error in the full mobile MuJoCo model. Exercise a nontrivial detour, return to start, a tighter user rectangle, impossible goals, an obstacle change, depth loss, odometry faults and replay of a saved survey. Require zero contacts or boundary excursions, final position error ≤50 mm on reachable test goals, and fail-closed refusals. Do not qualify physical motion from simulation. Before hardware, calibrate the depth frame, measure slip and stopping distances, and repeat against an independent ground reference. This experiment excludes stairs, glass, overhangs outside sensor coverage, people and pets.

**Research basis.** [Orbbec's Gemini 335 specifications](https://www.orbbec.com/products/stereo-vision-camera/gemini-335/) give 90° × 65° depth FOV, 0.10 m minimum and 0.26–3 m optimal range. Use actual calibrated intrinsics, not a guessed FOV or an assumption of reliable near-field depth. The [ROS depth-to-scan package](https://docs.ros.org/en/jazzy/p/depthimage_to_laserscan/) illustrates using depth for planar navigation; because this camera sits low and points down, project a height band rather than copying one image row. [Olson's scan-matching paper](https://april.eecs.umich.edu/pdfs/olson2009icra.pdf) motivates constraining registration with a motion prior. [Nav2 keepout guidance](https://docs.nav2.org/rolling/configuration_and_development/configuration_guide/core_servers/costmap_2d/costmap_filters/keepout_filter/) explains why center-only checks are insufficient. These are design references, not runtime dependencies.

**Mission memory:** Track each object by visual identity, last observed pose, uncertainty, current status, failed approaches and evidence. Keep `candidate → eligible → targeted → held → released → verified` distinct. On loss return to search near the last confirmed position, not the original pickup point. Keep an explicit list of deferred items. Summarize older turns rather than growing the prompt without bound; only a small number of relevant images go back to the model.

**Mission rules:** Locate and verify the bin before collecting. Never drive on a stale map alone. While carrying, prioritize delivery, not another pickup. On ambiguity, inspect once more or leave the item. Mark skipped objects with reasons. Report `complete`, `partial`, `blocked` and `failed` separately. An empty frame is not an empty playroom; completion requires coverage of the permitted area. Start with a single level, no stairs, no people or pets in the work area.

**Outcome checks:** A blocked gripper alone is not enough. Combine aperture, motion/load trends, wrist evidence and change at the original location. Match the released object to the designated box, not simply disappearance from the floor. An uncertain delivery remains `unverified`, not `binned`. Only an independent outcome check can advance the task ledger; the model cannot award itself success. Update stale tracks after losses or relocalization.

### Evaluation, cost and skill management

#### Comparison matrix

| Run | What it isolates |
|---|---|
| A. Evaluator-only controlled hold and lift | Physical feasibility. Not a competing policy or evidence of autonomous picking. |
| B. Fresh Astra programs | Zero-shot result; no cached skills, demonstrations or fallback. |
| C. Same as B, with reviewed skills available | Value of reuse and recovery versus writing every program from scratch. |

For competing policies use the same initial states, eligible objects, allowed sensors, retry limits and wall-clock budgets. In the parked benchmark remove navigation for all contenders. Freeze prompts, software, model versions and configs before scoring. Keep development layouts and final evaluation layouts separate. If a held-out case is used to improve code, move it into regression coverage and replace it before the next evaluation. Repeat a subset to quantify model variability.

**Full-task target:** 20 unseen single-playroom layouts × six eligible toys, varying clutter and user bounds, 15 minutes per layout including model wait time. Require ≥108/120 toys settled in the designated bin, ≥16/20 fully cleared layouts, no non-toy pickups or wrong-bin releases, and no boundary violations, prohibited collisions or tip-overs. A failed trial retains its original denominator. Verify with per-object geometry and settling, not just the object center. Count only unique toys still in the bin at the end. These thresholds are proposed acceptance goals, not forecasts or safety certification.

**Report:** verified toys per wall-clock hour, first-attempt and eventual grasp success by shape, transport retention, wrong selections, false delivery claims, rejections by cause, interventions, p50/p95 inference latency, model calls, tokens and cost per correct delivery. For zero deliveries show total spend and no cost-per-success estimate. Compare the same layouts side by side.

**Cost control:** Start with offline mocks, then a single paid smoke test, then ten parked runs. Estimate the larger campaign from actual billed usage before expanding. The full 20-layout suite has a five-hour wall-clock ceiling per variant before setup overhead; only advance finalists. Never make paid calls from default tests, continuous integration or an implicit sweep.

**Run artifacts:** Save `runs/astra_amp/<run-id>/` with redacted configuration, code and prompt hashes, model ID, calibration/robot versions, tool requests, generated source, accepted and rejected segments, measured trajectories, outcome evidence, timings and a separate evaluator verdict. Store only the necessary decision images by default. Keep traces for debugging and evaluation, not as an imitation dataset. Keep physical home imagery local unless explicitly authorized for cloud processing; do not retain secrets or hidden model reasoning.

**Skill promotion:** Candidate → parameterized pure program → review → deterministic tests → simulation regression → held-out comparison → approved manifest. Store source hash, supported geometry, preconditions, required sensors, expected outcomes, failure modes and rollback version. No automatic import from run logs. All reused skills still go through the same isolated runner and independent validator. Roll back by pinning the previous manifest or disabling reuse.

### Simulation delivery order and release checks

| Increment | Reviewable result |
|---|---|
| **1. M0 + M1** | Parked-block fixture, independent grader, camera overlays and measured jaw/IK error report. No API spend. |
| **2. M2** | Isolated Python runner, validator, nonblocking executor and mock hover demo. Include stale-input, timeout, invalid-plan and worker-death tests. |
| **3. M3** | Responses integration, one Astra-generated simulated block lift, ten-trial scorecard and replayable trace. **First decision point: continue, fix geometry, or revise the program interface.** |
| **4. M4 + M5** | Six-shape comparison and verified pickup → drive → drop demonstration. |
| **5. M6 + M7** | Mixed playroom scenes, bounded navigation and held-out cleanup report. |
| **6. M8** | Reviewed skill library, paired cost/performance comparison and rollback test. |

### Phase 1 exit: two scorecards

1. **Fixed:** run the ten block trials, six-shape grasp suite and a matched set of 20 pick-and-place trials with both target and low receptacle in reach. Require the M3 and M4 thresholds, ≥18/20 verified placements, and correct refusal on separate unreachable targets and base requests. Include 20 mixed scenes with reachable non-toy distractors and require zero non-toy grasp attempts. Save fixture dimensions, offsets, camera settings, object list and failure traces for Phase 2.
2. **Mobile:** run the full M4–M7 tests, including the 20-layout cleanup suite. Exercise lost frames, obstructed routes, interrupted API calls, dropped toys and wrong-box rejection. Run the M8 comparison; if reuse does not improve results, keep fresh generation rather than blocking transfer on an optimization.

Require both scorecards, passing isolation and stop tests, and a frozen release manifest before physical trials. Record the exact package, prompt, model, fixtures, calibration and limits. Keep fixed and mobile results separate. If a physical discrepancy changes the controller or model, rerun affected simulation tests before resuming hardware trials.

## Phase 2 — Fixed arm and USB cameras on this desktop

**No wheels or Pi.** Secure the five-joint arm (four positioning joints and gripper) to the bench. Connect its USB servo interface, Orbbec Gemini 335 RGB-D camera and wrist RGB camera directly to this computer. Use a separately qualified actuator power supply and independent stop. USB provides the control link, not arm power. Put the toy and low receptacle within the fixed arm’s reach; no shoulder pan means not every side-by-side arrangement is possible.

1. **Read-only commissioning.** With motion disabled, identify the arm interface and both cameras by stable IDs, confirm joint order, directions, units and limits, and measure simultaneous frame rates, depth alignment, timestamp skew and USB reliability. Establish the independent stop and supervised recovery procedure before powered motion.
2. **Calibrate and match the simulation.** Measure the bench plane, camera intrinsics, front camera-to-arm and wrist hand–eye transforms, jaw travel and fingertip offset. Compare jaw overlays and target locations at unseen positions. Require the M1 accuracy bound or tighter measured clearance. Recreate the measured fixture in `sim --profile fixed` and repeat the paired simulation before scoring the bench.
3. **Shadow mode.** Run the agent on real observations with the command path disconnected. Inspect projected paths and obstacle clearance. Verify out-of-reach targets, stale observations, wrong devices and all requested wheel movements produce no motion. Use a clear test scene and obtain permission before sending physical images to the API.
4. **Supervised motion.** Start with reviewed unloaded movements, then a soft block, then bounded Astra-generated proposals. Require explicit authorization for each physical trial. Check the stop with the arm supported. Stop on unexpected contact, calibration drift, tracking loss or an uncertain hold. Do not change placements mid-trial to rescue a failed pick.
5. **Matched comparison.** Repeat the Phase 1 fixed fixtures, including the 20 distractor scenes and unreachable targets, with the same objects, initial placements, prompts, retry limits and wall-clock budgets. Use independent observation to score each lift, hold and deposit. Report position error, slips, misses and timing alongside the corresponding simulated trials. If performance falls short, isolate calibration, friction, compliance or latency before changing prompts.

**Phase 2 exit:** ≥8/10 block trials, ≥48/60 retained grasps with ≥6/10 per shape, ≥18/20 verified placements, zero prohibited contacts or non-toy grasp attempts, and all stop, disconnect and fixed-base rejection checks passed. Record untested mobile cases as out of scope, never as passes. Freeze the bench report and release before moving the control computer to the Pi.

## Phase 3 — Complete robot on Raspberry Pi 5

Move the runtime to the Pi on the robot. Connect the arm controller, front and wrist cameras and separate DDSM210 drive interface locally. The **Pi owns control even when the desktop is off**. Use the desktop only for optional diagnostics or acceleration; no required desktop service may sit in the control or stopping path. If a perception dependency cannot meet Pi limits, qualify a lighter alternative and rerun its comparisons. Internet access is still needed for live Astra inference.

1. **Pi readiness.** Reproduce the locked environment on ARM64. Verify worker isolation, local watchdogs, power and thermal behavior, dual-camera bandwidth, memory and control deadlines under simultaneous load. Test API interruption, process termination and restart without resuming motion. A model timeout must never leave the wheels moving.
2. **Stationary transfer.** With drive disabled, recalibrate both cameras and the arm on the assembled chassis. Repeat the reachable block and placement tests against the matching stationary mobile simulation. Require ≥8/10 block trials and ≥18/20 placements before drive-enabled manipulation.
3. **Drive commissioning.** Separately qualify wheel direction, odometry, braking distance, independent stopping and stability with the arm stowed, then with an appropriate payload. Validate the forward view while carrying. Test on a clear, supervised single level without stairs, children or pets.
4. **Integrated cleanup.** Begin with one soft toy and a low tagged bin. Repeat the 20 carry-and-drop trials, then add mixed toys, non-toy distractors, a decoy bin and an open doorway outside the permitted rectangle. Verify obstacle and localization-loss stops, including refusal to leave the playroom. Compare supervised trials with the mobile simulation; never infer a physical pass from simulation.

**Phase 3 exit:** With the desktop disconnected, demonstrate ≥18/20 successful carries from a verified hold, then repeat the M6 recognition screen and full 20-layout cleanup evaluation to the same thresholds. Use an independent observer to score physical deliveries, interventions and unintended contacts. Report hardware results separately, including any tests not yet run. These gates qualify supervised testing only, not unattended household operation.

## Commands and reproducibility

Test snapshots, geometry, isolation, validation, cancellation, grading and API replay independently. Require a fresh-environment smoke test with no network after dependencies are installed.

Available now, starting from `software/` on the [supported Linux setup](../models/astra_amp/README.md):

```bash
cd models/astra_amp
uv sync --frozen

# Offline checks and a simulated mock program; no paid calls
.venv/bin/python -m pytest
.venv/bin/tidybot preflight --backend sim --profile fixed
.venv/bin/tidybot run --backend sim --profile fixed --scenario block --provider mock --seed 0

# Implemented M7 navigation component, full CAD, simulation only.
.venv/bin/tidybot-nav survey --layout studio --out ../../runs/astra_amp/my-map
.venv/bin/tidybot-nav go --map ../../runs/astra_amp/my-map/map.json \
  --bounds -.72 -1.08 1.75 1.05 --goal 1.30 -.33 --goal 0 0 \
  --out ../../runs/astra_amp/my-route
# Or use the Studio rectangle editor and --mission. See models/astra_amp/PLAYROOM.md.

# Offline mobile delivery and replay viewer
.venv/bin/tidybot run --geometry full --profile mobile --scenario tray --provider mock
.venv/bin/tidybot-studio
```

The current suites are `parked`, `shapes` and `tray`, not the proposed integrated cleanup benchmark. `--backend bench` supports only disarmed `preflight`; `--backend robot` and `--shadow` are not implemented. Use the [Pi harness instructions](PI_HARNESS.md) for a live trial. The [standalone Pi service](../robot/README.md) is separate from the proposed `--backend robot` movement backend. Mock runs do not count as live results. The paid API path requires verified pricing, model access and a finite budget.

**Next:** test the transition from a verified grasp to bounded navigation with a payload in simulation. Review the complete phase reports, calibration, local safety checks and runner isolation before seeking separate authorization for physical motion.
