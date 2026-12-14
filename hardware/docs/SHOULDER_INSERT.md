# Integral shoulder tower (merged with chassis)

**Prototype.** Not printed, load-tested or independently reviewed.

![Chassis with integral shoulder tower as printed, floor down](img/shoulder-insert/top.png)

The shoulder mount is merged directly into the white/chalk PETG `chassis` as one continuous part (`162.2 × 145.2 × 97.3 mm`). The tower rises straight from the chassis floor to the roof plane, where its top collar sits flush in the `body_shell` roof opening with a `0.6 mm` reveal. It holds the arm's `shoulder_lift` STS3215 servo directly in an integral analytic pocket with four M2 screws.

The SO-101 base, its `shoulder_pan` servo, `Rotation_Pitch_SO101`, `Motor_holder_SO101_Base`, and any bolted shoulder joint are omitted: the robot's drive wheels provide heading, and the arm begins directly at `shoulder_lift` with unmodified `Upper_arm_SO101` outward.

## Features

- **Monolithic chassis load path:** one continuous white/chalk PETG solid carries arm loads straight from the servo pocket and its four M2 clamp lands down through a tapered hollow stem (`3.2 mm` walls) directly into the solid chassis floor. There are no bolted shoulder feet, heat-set inserts, cross-bolt, or intermediate motor-holder sleeve.
- **Drive:** the [DDSM210 hubs](WHEEL_LINERS.md) attach on their own removable mounts, not to the tower.
- **Direct servo pocket:** the `32.10 × 25.10 mm` opening leaves `0.15 mm` nominal clearance per side at the STS3215 flanges (X) and case walls (Y). The servo drops in from above. The flat floor is at `Z = 91.45 mm`, with separate reliefs for the `+X` central rib and `-X` electronics cover.
- **Direct M2 clamping:** four teardrop bores pass through `2.2 mm` thick integral clamp lands (matching the stock SO-101 engagement for the servo's supplied M2 screws) with `Ø4.6 mm` teardrop access counterbores out to the sides (`4.5 mm` deep on `+X`, `11.5 mm` on `-X` at the screw axes).
- **Arm relief:** a concentric cylindrical scoop (`R = 14.5 mm`) around the `shoulder_lift` axis runs cleanly across the roof collar, clearing the upper arm by `2.50 mm` and `body_shell` by `4.73 mm` with no thin end walls and no cut in the roof.
- **Internal cable chase:** an open vertical bay beside the servo's `-X` 3-pin connectors (`8.4 × 12.8 mm`, widening to `18.8 mm` in Y above the `-X` screw bores) feeds a smooth 41° diagonal chute straight into the hollow stem and out a `22 mm` wide 45°-gabled rear arch (`Z = 26–49 mm`) toward the HAT and Pi.

## Section and rear view

![Rear isometric view of the chassis and integral shoulder tower](img/shoulder-insert/underside.png)

![Section through the shoulder tower, looking from the front](img/shoulder-insert/section.png)

- Below `Z = 54 mm`, the stem is `33 × 33 mm` (`X = ±16.5 mm`).
- From `Z = 54` to `84 mm`, the outer tower flares at ≤ 23° to a compact servo housing (`X = −29.0 … +23.5 mm`, `Y = −4.0 … +32.0 mm`), keeping the front face `3.81 mm` clear of the Gemini camera screws during shell lowering.
- From `Z = 97.8` to `110.0 mm`, a 45° roof cornice expands to the flush roof collar (`X = −33.0 … +35.5 mm`, `Y = −4.0 … +32.0 mm`), topped by the 10.3° roof plane with a `0.8 mm` 45° edge break.
- Inside the stem, the cavity starts on the solid floor (`Z = 23 mm`) and transitions at 41° directly into the `-X` cable bay, supporting the servo floor solidly from below with no flat internal ceiling and no bridges.

## Printing

The merged `chassis` prints floor down, `162.2 × 145.2 × 97.3 mm`, in white/chalk PETG with **zero supports**.

- Every outward flare and internal chute wall stays under 45° (≤ 23° lower flare, ≤ 44.5° roof cornice, 41° internal cable chute, 45° rear arch and floor ribs).
- All four servo screw bores and counterbores are teardrops.
- `print-check` (Bambu A1 mini, PETG, all 13 rules): **0 fail, 0 warn**.
- Tessellation closes watertight on the first attempt with zero collapsed triangles.
- Before printing the full chassis, print just the top `30 mm` with the same PETG profile. Check that the servo slides in without force and that all four M2 screws start without pulling the case into position.

## Assembly

![Chassis with integral shoulder tower, shoulder_lift servo and upper arm](img/shoulder-insert/assembly.png)

1. Fit the [two motor wheels](WHEEL_LINERS.md) and keep the hub pigtails clear of the tower.
2. Drop the `shoulder_lift` servo straight into the tower's top pocket and fasten all four supplied M2 servo screws through the teardrop side access bores before the shell goes on.
3. Route the arm servo bus lead and wrist camera cable through the `-X` cable bay, down the internal 41° chute and out the rear arch, and plug the servo lead into the `-X` connector.
4. Lower the shell over the chassis and servo, then fit `Upper_arm_SO101` to the servo horn and idler.

Arm loads go servo → integral tower and chassis spine → wheels/floor; the shell carries none.

## Checks

All of these are CAD checks. None is a physical fit.

- Upper arm to `chassis` over seven lift angles: no contact, minimum clearance `2.50 mm` (`body_shell` minimum clearance `4.73 mm`, `tools/validate_step.py`).
- The servo clears the tower when lifted straight out. Shifting the nominal servo `0.14 mm` in any of ±X or ±Y leaves it clear; `0.16 mm` causes contact in each direction (`tests/test_shoulder.py`).
- All four lower M2 screw axes align with the STS3215 pilot holes, have `2.2 mm` solid clamp lands, and pass a `4.0 mm` driver path from outside (`tests/test_shoulder.py`).
- The internal stem and chute have no flat downward-facing ceiling (`tests/test_shoulder.py`), and the `-X` cable bay, hollow stem and rear arch form a clear passage.
- The shell lowers cleanly over the chassis and servo without contact, and the battery exits through the rear hatch with the Pi deck installed (`tests/test_shoulder.py`, `tests/test_chassis.py`).

## Open

- No load, torque, vibration or creep testing of the printed PETG chassis and integral shoulder tower.
- Real-world servo pocket clearance and M2 screw engagement after printing; inspect layer adhesion along the tapered stem, cornice and floor junction in the slicer.
- With `Upper_arm_SO101` fitted the shell cannot be lifted off: the arm root overlaps the roof opening on the left as the shell rises, and in the straight-up pose the forearm is in the way higher up. Remove the upper arm at its horn first.
- The arm bus lead plugs and the IMX335-B wrist camera cable and plug have not been physically routed and bend-checked through the `-X` bay and chute.
