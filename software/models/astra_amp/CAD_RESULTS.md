# Live Astra × TidyBot CAD arm · desktop development report

**The ten-placement campaign passed 7/10, below the required 8/10.** Two prohibited contacts also independently fail the gate. All trials used MuJoCo, not physical hardware. Post-campaign changes and reruns below do not replace the original scores.

## What was actually tested

The desktop used a signed-in ChatGPT subscription with `gpt-6.2-astra`, not the separately billed OpenAI API and not the mock. The model received the front and wrist images, measurements, tool results and a robot brief. It wrote Python in the episode. For example, on seed 0 it calculated its approach from the observed near edge and the landing offset from the measured aperture. Its programs ran in isolated workers. The trusted controller and an independent physics grader determined what moved and what counted. No model saw the fixture seed, true cube pose, evaluator results or the mock control program.

The CAD import uses the six SO-101 arm meshes and five joint transforms, axes and limits from `ddsm210-common-mechanism`. Regression tests compare transformed vertices, anchors and axes against the untouched export at four arm poses, including nonzero roll, on both mounts. Contact patches are convex approximations of the original mesh vertices, not an attachment to the block. The base, cameras, servos, masses, torques and friction remain nominal. This is not a physical calibration.

## Frozen fixed-base scorecard

Run `software/runs/astra_amp/astra-cad-ten-v2/`, controller `fe30f40`, hardware checkpoint `29b443e`. Seven first-attempt successes, seven eventual successes. Eight cubes lifted and stayed up for at least two seconds. Seven settled with all corners inside the marked area. No drop or tip-over. The contact stops occurred before the close counter crossed its threshold and are counted here as failures, not skipped trials.

| Seed | Peak rise mm | Hold s | Outcome |
|---:|---:|---:|---|
| 0 | 43.82 | 12.70 | Placed |
| 1 | 47.31 | 14.47 | Placed |
| 2 | 41.85 | 26.52 | Hold verification failed; no release |
| 3 | 39.08 | 16.05 | Placed |
| 4 | 41.26 | 13.29 | Placed |
| 5 | 40.39 | 13.03 | Placed |
| 6 | 0.05 | 0 | Moving jaw link contacted cube; stopped |
| 7 | 44.74 | 12.10 | Placed |
| 8 | 0.04 | 0 | Moving jaw link contacted cube; stopped |
| 9 | 42.45 | 13.78 | Placed |

- 328.07 s wall time including cloud waits, 52 model calls. Median/p95 request latency 3.88/7.91 s. Reported input including cached tokens: 238,085; output: 4,144. These consumed subscription quota, not a dollar-priced API budget.
- No missed 20 ms controller ticks. Camera frame age p95 23.05 ms. Landing lateral error p95 2.41 mm among successful releases only.
- Eight trajectories replayed with zero joint discrepancy, including all seven placements. The two fault traces recorded the subsequent stop command instead of the applied command on the fault frame. Those replay mismatches are preserved in `audit.json`; the logger is fixed and regression-tested for future runs.

An earlier exploratory campaign (`astra-cad-ten/`) stopped after four starts: one success, two verification failures and a provider error. A separate initial live CAD proof (`live-cad-1/`) achieved a 48.74 mm rise and 12.65 s hold. Neither contributes to the ten scores.

## Mechanical controls and follow-up

`tools/hold_control.py` tested ten initially seated cubes per model without a policy or attachment, across the same 21–32 g and friction settings. All 20 stayed held. Median vertical slip during a 20 s wait was 0.69 mm with CAD fingers versus 0.56 mm with proxy pads. Peak simulated jaw effort reached 0.1994 N·m against a 0.20 N·m assumed limit. In the separate mobile mock control (`cad-turn-1/`), the CAD arm retained a block through a +0.295 rad chassis turn (encoder +0.324, requested +0.350). This is not navigation or delivery.

After the campaign, the host switched the hold check from a noisy extremal depth pixel to the median visible face, checked the hidden far edge and moving jaw link through closure, and bounded the contact height to preserve verification margin. Both original unsafe approach configurations are now rejected before motion in deterministic tests. These checks do not relax the independent grader.

**Targeted live reruns:** seed 2 passed after the perception change (`cad-regression-2`). Seeds 6 and 8 initially lifted but stopped with unverifiable high grasps. With the height guard and a more precise rejection reason, Astra revised the proposed closure in both cases and placed the cube without prohibited contact (`cad-center-6`, `cad-center-8`; 39.24 and 39.28 mm rise). All three successful reruns reproduced the recorded joints exactly. These were development fixes on known cases, not a new campaign.

The final package at `066849f` passed 51 offline tests and lint. The next decision requires a fresh, frozen ten-trial evaluation of that revision. Do not claim a passing M3 score, full Phase 1 cleanup or hardware readiness from these diagnostics.
