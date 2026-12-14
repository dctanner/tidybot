# Desktop test report · Phase 1 opening experiments

**Decision: offline block tests pass; Phase 1 is not cleared.** These were real headless MuJoCo executions with a deterministic mock provider, not live Astra calls. No device was connected by the software. Cloud spend: **$0**.

## Fixed stand · ten development placements

The cube was located from the simulated front depth image. Separate sandboxed programs requested a hover, descent/close/lift, dwell, then transfer/release/retraction. The evaluator sampled contact and object motion every physics step. All ten trials succeeded on the first attempt, with no detected drops, prohibited contacts, instability or rejected proposals. All ten saved command streams replayed with zero measured joint discrepancy on this machine.

| Seed | Initial x, y (mm) | Peak rise (mm) | Continuous hold ≥30 mm (s) | Settled in zone |
|---:|---:|---:|---:|:---:|
| 0 | 190, 0 | 51.95 | 4.986 | yes |
| 1 | 180, 1 | 51.01 | 4.983 | yes |
| 2 | 202, −1 | 53.18 | 4.965 | yes |
| 3 | 184, 2 | 51.28 | 4.962 | yes |
| 4 | 194, −2 | 52.14 | 4.921 | yes |
| 5 | 188, 0 | 51.83 | 4.968 | yes |
| 6 | 198, 1 | 52.66 | 4.965 | yes |
| 7 | 182, −1 | 51.20 | 4.965 | yes |
| 8 | 192, 2 | 52.12 | 4.985 | yes |
| 9 | 200, −2 | 53.03 | 4.987 | yes |

- Total wall time 110.84 s. No controller wakeups more than 20 ms late; worst lag 3.19 ms. Decision frame age p50/p95 15.53/23.72 ms. Ideal synchronized exposures; modeled skew zero.
- Absolute lateral error p95: 0.031 mm for the camera estimate, 2.00 mm at closure, 2.08 mm at landing. The fixture deliberately restricts lateral offsets to ±2 mm. These numbers cannot predict real calibration accuracy.
- Four-joint tracking error p95 0.0078 rad. Peak sampled shoulder/elbow/wrist/roll/jaw torque magnitudes 0.774/0.715/0.200/0.009/0.199 N·m. **Jaw effort is close to the assumed 0.20 N·m limit.** Check actual pad geometry, friction and available torque before interpreting this as a viable physical grasp.

## Mobile chassis · two separate development checks

1. Parked, base unlocked: one complete placement, 51.97 mm rise, 4.987 s retained, no prohibited contact.
2. Loaded turn: 49.83 mm rise, 5.615 s retained and still held at the end. Requested +0.350 rad, encoder +0.323 rad, true chassis +0.294 rad. Correct sign but meaningful under-rotation and slip. **Not a delivery.** No route or docking claim.

## Test environment and evidence

Linux x86-64, CPython 3.12.16, MuJoCo 3.17.0, EGL, uv 0.13.15. A fresh project copy with `uv sync --frozen --offline` passed **39 tests** in 17.24 s with IPv4/IPv6 socket creation blocked by seccomp. A separate offline hover completed in 1.58 s. Tests include FK versus MuJoCo jaw faces, nominal projection at unseen poses, all ten rendered placements, stale/invalid streams, sandbox enforcement and limits, cancellation, replay refusal, bad paths, simulated turn, drop and push controls, locked stop and mocked Responses tool IDs. The outer network-namespace harness conflicted with nested worker namespaces on this host, so the network denial was tested using an inherited syscall filter instead.

Local evidence under `software/runs/astra_amp/`: `parked-v1/scorecard.json`, `parked-v1/0/replay.mp4`, `mobile-v1/`, `turn-v2/replay.mp4`. Each trial has its own source, fixture and version hashes. Lockfile SHA-256: `654ec91028a36f31acc96e19ac98ca2060be3152e6d237937c493137d381eb88`.

## Still open

No API credential or authorized pricing/cap was available for the live smoke test. The live Astra lift and 8/10 development gate are **untested**, not passed by these mock results. The six-shape suite, low-box placement, distractors, mixed-room recognition, navigation, recovery, held-out cleanup, paired skill comparison and release qualification remain outstanding. Do not advance to hardware on this evidence.
