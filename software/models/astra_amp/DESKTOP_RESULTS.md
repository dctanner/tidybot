# Desktop simulation and calibration results

**Decision:** the frozen live parked-block gate passed. The desktop is prepared for disarmed USB observations. **The full simulation release and physical motion gates have not passed.** No physical arm commands or USB images were used for these scores. `BENCH.md` is the commissioning procedure. The latest simulation code is `1435ad3`; the individual experiment snapshots below predate later additions.

## Live model results

The signed-in ChatGPT subscription supplied `gpt-6.2-astra`. No separately billed API provider was used. The following results are distinct from the offline controller tests.

| Experiment | Evidence and result |
|---|---|
| Fixed parked block, `astra-cad-ten-v3` | **9/10** both first-attempt and eventual placements on a clean archive of `2dabc2e`. 10 lifts held ≥2 s, no forbidden contacts or instability. All ten trajectory replays had zero measured joint discrepancy. Seed 3 stopped with an occlusion check after lifting. The prior 7/10 campaign is retained separately. |
| Mobile CAD arm, `tray-astra-mobile-01` | One live pick → straight drive → tagged placement, independently verified. No prohibited contact. |
| Mobile with CAD chassis, `astra-full-tray-01` | One live delivery in 51.93 s, 9 model turns, 1 rejected proposal. 48.32 mm peak rise, 29.11 s retained, 114 mm encoder travel, cube settled in the tray. `replay-3x.mp4` is a replay of this trial, not a household mission. |
| Interactive calibration, `grid-01` | Astra selected measurement prompts from numerical tag counts and joint coverage. The host fitted the parameters locally. No program, camera image or servo command is required by this coach. |
| Recognition, `screen-live-01` | Front-only baseline: 83/100 toys identified. All 17 rings missed. No non-toy labeled toy. |
| Recognition, `screen-live-02` | Fresh layouts, numbered front and wrist views: **97/100** toys identified, including 14/17 rings. Of 100 non-toys, 96 classified leave, 4 not detected (two socks, two cables), none labeled toy. |

The block campaign took 390.18 s, including 66 model calls. Median/p95 response times were 3.87/6.15 s. There were 8 link-clearance and 3 occlusion rejections, one controller wake more than 20 ms late, and no physical intervention. Camera age p95 was 24.09 ms. Lateral error p95 was 2.00 mm at closure and 2.56 mm on completed landings. This is a development fixture with ideal rendered depth and only ±2 mm lateral offset.

Recognition used static synthetic scenes, ten objects per screen, depth components and an observation-only classifier. The two views are independently rendered poses, not a live identity handoff during approach. The different layouts and amended brief prevent attributing the entire gain to the wrist camera. A missed object stays in the denominator. **Zero false-positive labels are not proof of zero non-toy grasp attempts in mixed cleanup.** The four missed possessions are a reason to keep unknown space blocked.

## Offline end-to-end simulation tests

Real MuJoCo physics, optics, numerical worker, validator and independent outcome checks; **scripted mock provider**, not live Astra. Each retention case has a new scale, placement and rotation, one nearby object and a wall. The central lane explicitly designates the target. The mobile retention profile is unlocked but parked. These tests used the CAD arm on the simplified chassis, except for the separately tested `full` profile.

| Retained ≥30 mm for ≥2 s and reported | Block | Car | Ball | Ring | Brick | Duck | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed | 10 | 10 | 10 | 10 | 6 | 9 | **55/60** |
| Mobile | 10 | 10 | 10 | 9 | 7 | 10 | **56/60** |

`shapes-fixed-02` and `shapes-mobile-02` used revision `2b47bf9`, seeds 200–209. Eight ambiguous post-lift detections and one jaw-clearance rejection counted as failures. No detected drops, prohibited contacts or instability. The first developmental controls retained 36/60 each. Changes included a physically flat foot on the previously rolling duck, an observed-width clearance check and a different mock approach. The newer seeds are not repeated attempts on the original scorecard.

`tray-fixed-02` passed **20/20** and `tray-mobile-02` passed **18/20**. Two mobile runs stopped holding the item when the route could no longer be verified. No drops, prohibited contacts, instability or wrong-box releases. Both runs used the same updated tag offset, not the earlier position that clipped near the edge of the fixed camera image. These are pick-through-placement runs, not a separate campaign starting from an evaluator-seated hold. The straight-lane controller reacquires the tag and depth after each step; it is not a general obstacle avoidance policy.

`route-test-02`: **7/7** full-chassis navigation component cases. A clear room, a doorway with decoy, and a cart removed after a stop each reached the designated dock after approximately 0.728 m. A persistent obstruction and wrong tag stayed blocked. Missing forward depth and injected odometry divergence stopped the controller. Travel is along a prealigned, surveyed lane. No SLAM comparison, autonomous exploration, detours or carried-object recovery is implied.

## Calibration and physical readiness

The two A4 panels contain 48 unique markers each. Rasterizing and decoding the actual PDF recovers all 96 IDs at the expected metric centres. The CAD calibration fixture rendered both cameras with perturbed extrinsics and three nonzero arm encoder biases. The solver accepted 15 poses, reserving the last two for validation. P95 residuals: 0.69 px front, 0.72 px wrist, 0.65 mm front depth and 0.40 mm wrist rays intersected with known planes. Simulated intrinsic parameters are known; a separate independent projection test exercises lens fitting. Real focus, distortion, grid flatness, hardware dynamics and sensor latency remain unmeasured.

The final local suite passed **78/78 tests** in 62.76 seconds, including the physical-model comparisons, short live-clock mock delivery and sensor-loss checks. A clean archive of the preceding revision also passed its then-current 76 tests with IPv4 and IPv6 socket creation denied. Lint, formatting and lockfile checks passed.

The machine enumerated one Xitech UVC device with two nodes, **no Gemini 335 and no stable USB serial arm adapter**. No identity was guessed. The optional Orbbec v2 SDK imports locally. Tests exercised a pseudo-terminal, corrupt/short packets, enabled-torque refusal, ID checks, aligned-depth scaling, skew, candidate binding and calibrated twin rendering. This does not establish that the actual hardware or firmware will support the requested capture profiles.

## Remaining work before release

1. Test real sensor alignment, joint direction and zero references and residuals on independent stationary poses with the arm supported and torque disabled. Compare the fitted twin with the desk setup; resolve any model discrepancy and rerun the relevant simulation tests.
2. Complete the live varied-grasp, carry and mixed-scene evaluations; integrate recognition with tracking, occlusion recovery and verified delivery. Treat false stops as failures, not permission to relax safety checks.
3. Complete autonomous two-room coverage, dropped-item recovery, the 20-layout × six-toy benchmark, reviewed-skill comparison and rollback. Freeze and review both release scorecards. No actuator driver or powered-motion permission is provided by this package.

Local evidence is in `software/runs/astra_amp/` under the run IDs above; raw run directories are ignored by Git. Replaying a historical campaign requires its exact fixture and package, not a later modified checkout.
