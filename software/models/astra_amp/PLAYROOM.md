# Navigate one bounded playroom

**Simulation only.** This mode uses the full mobile CAD model, a stowed empty arm, wheel feedback and depth from the [virtual downward-facing camera](README.md), not the level Gemini mount. It needs neither cloud inference nor a physical device. The permitted rectangle applies to `tidybot-nav`. The older corridor and manipulation fixtures are separate experiments; they do not inherit a map just because it was drawn in Studio.

The same map editor runs in standalone Studio and [Roam’s Studio workspace](../../roam/tidybot-studio/README.md#open-the-full-workspace). [Pi-powered manipulation trials](../../docs/PI_HARNESS.md) are separate from this deterministic navigator.

## Survey, draw, drive

From `software/models/astra_amp` in a full checkout:

```sh
uv sync --frozen
.venv/bin/tidybot-nav survey --layout studio --out ../../runs/astra_amp/my-map
.venv/bin/tidybot-studio
```

1. Open [Studio → Playroom map](http://127.0.0.1:8740/#sim/map). For Roam, add `--roam` to the Studio command above and open **TidyBot Studio → Studio workspace → Playroom map** instead. Select **my-map**. If Studio is already running, use **Refresh** instead of launching another server. Studio indexes simple run directory names directly under `software/runs/astra_amp/` (letters, numbers, `_`, `-`).
2. **Draw box** from one corner to the opposite corner, or enter metre limits in the four fields. The origin **S** is the wheel axle midpoint at startup, initially facing right (+x). Up is left of the starting robot (+y). The solid gold rectangle is the outer limit. The dashed line shows where the axle can go after reserving 28 cm for the complete stowed robot and 5 cm extra margin on every side.
3. **Add goals** by clicking observed free space. Optional **Return to start** adds `(0,0)` as the last waypoint, not a final heading. Up to 12 destinations are allowed. Light cells indicate observed obstacles. Dark, unseen cells are not permission to drive. A route is previewed only if all goals pass the same planner used by the CLI.
4. **Export mission** saves `playroom.json` locally. Use the displayed terminal command, updating the download path and choosing a new output directory. Studio does not issue motion or modify the active route. Changing the limits requires a new mission.

```sh
.venv/bin/tidybot-nav go --layout studio \
  --map ../../runs/astra_amp/my-map/map.json \
  --mission ~/Downloads/playroom.json --out ../../runs/astra_amp/my-route
```

5. Refresh Studio, select the survey and then the run in **Navigation trace**. Follow new position fixes or scrub a completed run. Enable **Compare wheel odometry** to see the pink encoder-only track. The green trace is the estimated path, not simulator ground truth. The map for a finished run shows its final observations, even if you scrub back to an earlier pose.

### Reproducible example without the browser

```sh
.venv/bin/tidybot-nav go --layout studio \
  --map ../../runs/astra_amp/my-map/map.json \
  --bounds -.72 -1.08 1.75 1.05 --goal 1.30 -.33 --goal 0 0 \
  --out ../../runs/astra_amp/roundtrip --extend ../../runs/astra_amp/expanded
```

Bounds are `xmin ymin xmax ymax`. The program never clamps an invalid goal, enlarges the bounds, or executes an initial portion if a later waypoint fails preflight. `--extend` writes a **separate** expanded map after a successful run. It incorporates new lines of sight without rewriting the original survey or altering the static localization reference. For example, the table hides `(1.20,0.35)` from the starting survey. The round trip above makes it observable. Select the expanded map and export a new mission; the old file is bound to the original map ID.

Each `go` starts a **new** MuJoCo world at the same marked reference pose. Choose the same `--layout` for survey and navigation (`studio`, `chairs`, or `open`). The robot does not recognize an arbitrary starting position. A SHA-256 map ID checks consistency, not provenance; use only your own maps. The initial turn needs a known clear disc of radius 36.5 cm. Survey rotation has its own bounds (override with `--bounds`); no translation is permitted while surveying. Map axes span ±3.5 m at 25 mm resolution, not all of which will be observed. The planning camera uses the experiment's calibrated pinhole approximation and 0.10–3 m depth window. Stored camera intrinsics and a real sensor's missing-depth behavior still need physical validation.

## How localization and containment work

- The original `corridor.py` tracked distance along an aligned lane. `navigation.py` instead back-projects valid, robot-masked depth with the camera offset and tilt. It estimates local obstacle ranges by azimuth, distinguishes floor and obstructions, and matches vertical structure. Empty or missing rays do not authorize space. Newly seen obstacles stay blocked for the rest of that map; survey again to remove obsolete ones.
- The first scan fixes the coordinate frame. Differential odometry predicts the next `(x, y, yaw)` at each stop. A robust point-to-line least-squares fit aligns overlapping depth points with prior scans, regularizing poorly observed directions toward odometry. After survey the reference is frozen. Weak matches, excessive corrections or inconsistent encoders stop the run. A featureless wall can still leave one direction poorly constrained.
- `playroom.py` runs clearance-weighted eight-neighbor A* with no diagonal corner cutting and checks line-of-sight shortcuts. Occupied and unknown cells are inflated by the robot envelope, margin and discretization allowance. The route is rechecked at each settled view and replanned if blocked. Turns are in place; forward segments are at most 10 cm. A separate 50 Hz permit checks the allowed wheel sequence, encoder progress, arm pose and next projected position. No global pose, room geometry or test ID is supplied to the estimator or planner.
- The evaluator independently measures simulator pose and checks a conservative sphere around **every robot geometry** at every 1 ms physics step. It records clearance, contacts and goal errors in `navigation.json`; `physics.npz` contains sampled evaluator poses for rendering. The blue footprint is not a guarantee for an extended arm, payload, unmodeled sensor mount or humans moving into the blind spot. No drop-offs, glass or overhead hazards are supported.

## Historical verification on the development desktop

These scores predate the current axle and arm datums and stowed pose. Survey a new map and repeat the checks before evaluating this revision.

```sh
.venv/bin/python tools/check_navigation.py --prefix my-check --jobs 4
.venv/bin/python -m pytest -q
.venv/bin/python tools/check_studio.py  # optional browser group, see README
.venv/bin/python tools/render_navigation.py ../../runs/astra_amp/roundtrip \
  --map ../../runs/astra_amp/my-map/map.json --speed 4
```

`playroom-final-checks.json`: **20/20 expected outcomes in real time** on this desktop. Four full-turn surveys, six successful driving cases, three injected sensing stops and seven preflight refusals. No prohibited contact, instability, excursion or missed 20 ms control tick was reported in 344,440 simulated physics checks. All 14 requested waypoints in the six driving cases were reached within 13.3 mm of their requested coordinates (test tolerance 50 mm). The worst localization error at measured stops was 7.2 mm. Small errors here do not predict physical accuracy.

| Route | Maximum position error at fixes | Maximum encoder-only error on same motion | Minimum body margin to rectangle |
|---|---:|---:|---:|
| Table detour and return | 4.6 mm | 344 mm | 243 mm |
| Additional furniture | 5.6 mm | 344 mm | 243 mm |
| Four-waypoint loop | 3.9 mm | 555 mm | 183 mm |
| Tight boundary | 3.6 mm | 228 mm | 85 mm |
| Crate moved into the planned path | 4.9 mm | 307 mm | 205 mm |
| Perturbed survey and run | 7.2 mm | 364 mm | 226 mm |

The moving crate test inserts the obstruction **between** motions, not mid-step. The stress test adds 0.4% multiplicative depth noise, 3% missing samples and 1% encoder scale error; it is not a measured noise model. The refusal cases include a center inside the box with insufficient overhang clearance and a start and goal that would require leaving the permitted area to connect. A stale snapshot, missing depth or encoder jump halted before the next segment. An additional Chrome test drew a rectangle, exported the JSON, checked the invalid inset case, ran the exported mission in MuJoCo and replayed the result.

Design references and future release checks are in [the manipulation plan](../../docs/ASTRA_MANIPULATION_PLAN.md). Integrated toy collection while navigating, autonomous area coverage and physical-wheel qualification remain separate tasks.
