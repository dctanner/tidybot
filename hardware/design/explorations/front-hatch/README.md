# TidyBot · front-service engineering study

**Review only — do not print or power this assembly.** This branch keeps its CAD, findings and viewer separate from the published guide. Open `Front-hatch.html` in a WebGL 2 browser. Select **Hatch open** and drag the angle slider. `Hatch-motion.mp4` is an illustration, not a motion or latch test.

## Form and packaging

| Feature | Nominal geometry in mm |
|---|---|
| Roof edge | The sloped reference `e2156e1` used R18 sides, R16 nose and R30 tail with a 1.5 mm, 45° lead-in. The study uses those profiles instead of a uniform R5.5. Vertical nose and tail walls accommodate the long floor and front drawer path. |
| Roof and tower | Roof through Z112.5 at Y0; 10.2866° upward toward the rear. The integral tower rim follows that plane, with no raised collar. The servo body, horn and moving arm remain above the roof. |
| Lift joint | Axis along X at Y0.920, Z130.199, about 3.08 mm forward and 9.00 mm lower than `5eeb77c`. The upper case, pocket, screw accesses and servo frame rotate together. Do not reuse the previous joint zero or assume unchanged reach. |
| Front hatch | 118 mm wide, R8 upper corners, 99 × 28 optical window. Two internally fitted PETG split pins; no steel axle. Two 5.5 mm wide lower leaves, approximately 10 mm long, engage chassis slots. |
| Rear | One keyed rocker opening with a flat seating area and one high bank of eight slots. No lower grilles, rear hatch, small caster or small-caster mounting holes. |
| Internals | Front #2692 ball caster, DDSM210 wheels on the 135 mm track, flat 100 × 46 × 21 pack above the caster recess. Two independent seats on one bridge support the level Gemini at Z74.5. |
| Rear stack | PCB undersides at Z32 / 54 / 76: servo driver, DDSM driver, Pi 5. The rotated low board sits on 9 mm posts. Four offset links align the upper pair with the smaller board. The USB elbows are allowances, not selected parts. |

Forward is −Y, ground Z−2. The review STEP is an assembly, **not a print plate**. Purchased parts are simplified; some cables, fasteners and the optional wrist camera are omitted. `cad/step` contains seven changed part definitions, including two copies of `hinge_pin` and four of `stack_saddle` per assembly. The released wheel mounts and official arm parts are not replaced.

## Opening and checks

With power isolated and the arm supported clear of the hatch, release both underside leaves. The bottom first travels out, then rises to the illustrated 99° position. Support the panel by hand. The pins are not a hold-open mechanism. Leave the camera on the chassis. The pack view represents a disconnected dummy, not a live battery exchange.

The [mechanical screen](cad/generated/mechanical-review.json) recorded 574 successful nominal checks. It includes a flush-plane measurement, the upper arm at seven shoulder positions (5.25 mm minimum sampled shell clearance), the upper housing during shell descent, the hatch against the camera and surrounding parts, the straight dummy-pack path, and the populated board and USB allowances. The first 6° use a prescribed clip displacement. This does not establish elastic strain, fatigue life, impact resistance, optical coverage or a safe powered trajectory.

**Print hold:** [Print-check](Print-findings.md) ran all 13 rules individually on the seven PETG STEP files. The A1 mini rear-wall-down shell has 38 fail-level findings: 20 floating-region and 18 unsupported-overhang flags. Review the 127 mm bridge, local thin-wall flag, latch support and pin roots. The other six have no fail-level findings; warnings remain. The shell does not use the old roof-down orientation because the long vertical nose increases its footprint on that plane.

Bambu Studio CLI test slices used a 0.4 mm A1 mini, 0.2 mm layers and textured PEI. All seven completed; the shell with automatic supports was estimated at 333.37 g / 12 h 47 min. The shell log included a floating-fill diagnostic; OpenGL thumbnail generation was unavailable. Successful slicing does not resolve the print hold. No parts have been physically tested.

**Other holds:** check the standoff and screw stack-ups, actuator limits, wiring, actual pack retention, latch and pin strength, cooling under the single grille, and rearward tipping with the small caster removed. Neither 5 V regulator should be connected to the other. The Pi power link is not designed or qualified here.

## Reproduce from the engineering checkout

Run from `hardware/` with `.venv-cad` and the vendor CAD collection. These commands only refresh this study. The print checker is expected to return exit 1 until the shell findings are resolved.

```sh
D=design/explorations/front-hatch
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts body_shell front_hatch hinge_pin chassis camera_bridge pack_slide stack_saddle
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_service.py"
.venv-cad/bin/python -B "$D/review_assembly.py" /tmp/TidyBot-front-service.step
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/concept.py"  # fast-simplification for the display LOD
```

TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). See the repository notices for scope and attribution.
