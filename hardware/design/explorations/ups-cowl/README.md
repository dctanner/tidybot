# TidyBot · removable UPS carrier

**Mechanical study only. Not cleared for printing, charging or power-up.** Open `Cowl-and-UPS.html` in a WebGL 2 browser, choose **UPS removal** and drag the slider. `UPS-removal.mp4` shows the same service sequence. Teal marks the removable adapter. Gold highlights the two service screws, not a material specification. Purchased components are simplified in the review views.

## Two screws on the robot

The UPS and its adapter come out together. No fastener passes up through the chassis to hold the UPS. The wheel connectors and brackets carry no UPS loads. Two integral tongues at the front of the adapter locate in the back of the shoulder tower. Two accessible tabs screw down onto outboard rear posts.

| Interface | Nominal specification |
|---|---|
| Adapter | 3 mm open frame, flat underside; 112.2 × 66.35 × 9.5 mm including the raised pads and tongues. One piece in PETG. |
| Tower | Two 6.8 mm wide tongues on 20 mm centres. Each captured in a 7.4 mm wide slot with 0.3 mm top clearance. Two lower lips carry the front edge. No screw in the tower. |
| Chassis fasteners | **Two 3 × 8 mm K30 countersunk plastic thread-forming screws**, length including the head. Proposed Ø5.5 mm, 90° head; Ø3.4 clearance holes in the tabs. Not M3 machine screws. |
| Chassis pilots | Ø2.5 × 6.4 mm blind pilots at X±51.6, Y74. Nominal entry 5 mm including the lead, 1.4 mm spare depth. These dimensions are trial values, not torque guidance. |
| Module fasteners | Four separate bench fixings at the original 86 × 46 mm centres. The adapter carries the board on four integral 6.5 mm pads. A nominal M3 × 14 button through 3 mm frame + 6.5 mm pad + 1.6 mm PCB would enter a matching upper column 2.9 mm. Confirm the kit threads, actual length and head before ordering. |

### Fit and removal (unpowered)

1. Start with a dummy module or an empty, disconnected board. Fit the four module screws to the loose adapter on the bench. Keep the module's upper guard space clear. Check connector and solder clearance without clamping or bowing the PCB.
2. Support the arm, isolate power, free the harness and remove the shell. Seat the carrier 9 mm aft of its final position. Slide forward until both tongues engage. The two outboard tabs should rest on their posts without pressure. Do not use the screws to draw a misaligned part home.
3. Install the two countersunk screws from above. Use a sample printed in the same orientation first. Confirm pilot depth, head fit, plastic retention and removal cycles. Stop for whitening, cracking, spinning or a proud head. Self-tapped plastic threads are not unlimited-use inserts.
4. For removal, disconnect the leads and remove the two accessible screws. **Slide the whole unit 9 mm toward the rear before lifting.** The four bench fixings remain installed. Do not lift against the tower or pull on the leads. The wheels stay in place.

## Packaging

Coordinates in mm, forward −Y, ground Z−2. The front PCB stack uses the transforms from `main` at `5eeb77c`: Pi 5 underside Z36.5, two 20 mm tiers, servo HAT below the inverted DDSM HAT. Four 1.2 mm insulating collars above the 0.2 mm shims take the place of the camera bracket lands. Fit the underside Pi fasteners before the retained front #2692 caster. There is no small rear caster. Verify actual balance and tipping stability.

The roof and shoulder rim share a 10.2866° pitch. The upper nose slopes inward and rolls into a vertical skirt around the caster. R16 nose, R18 sides and R30 tail use the original sloped design’s bevel profile. At Y0 the roof plane is Z104.2. Its projected underside clears the highest header at Y−76.25 by about 1.75 mm, with more space inside the camera cowl. The lift axis runs along X at Y−1.08, Z121.53. Recalibrate before any operation.

The level Gemini sits at (0, −83.8, 104.7) in the one-piece shell. The 94 × 27 mm aperture opens through the cowl. Measure the tips of the two M3 × 6 screws through the 3 mm mounting ears: **3 mm maximum** projection. Check the USB elbow, lead slack and optical coverage. Support and remove the upper arm for shell service. Free the low rocker and camera harness before lifting the shell past the UPS; fit the rocker after lowering the shell. Cable service, charging access and cooling still require review.

## UPS and insulation hold

The [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) sits horizontally with cells up. The 93 × 60 mm board is centred at Y53.1, underside Z71. The plate spans Z61.5–64.5. An open centre leaves the space beneath the electronics unobstructed. The [manufacturer STEP](https://files.waveshare.com/upload/3/38/UPS_Module_3Sstep.zip) has Ø3.1 holes, versus Ø3.0 in the wiki. The actual underside components, acrylic hardware, cables and cell fit are not fully modelled. Measure them. Do not modify the purchased board.

**Do not energise this configuration.** The lower kit frames and shield are omitted from the study. [Waveshare, Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) requires its acrylic insulating board before use. Air space, printed pads and a successful bench current test do not demonstrate equivalent protection. Resolve that requirement with the manufacturer or accommodate the specified insulation before use. Do not tie regulator outputs together.

## Evidence and reproduction

The [mechanical screen](cad/generated/mechanical-review.json) recorded 856 successful nominal checks. Both countersinks cleared the straight driver envelope. Nominal adapter-to-wheel-connector distance was 2.445 mm; plug-to-PCB distance was 11.391 mm. The original motor cable bend remains only 0.70 mm above the floor. The UPS rear clearance is 0.50 mm, and the provisional upper guard has only 0.30 mm to the shell. Check the actual guard, leads, cells and spacers before committing to this height.

The screen covers the sampled slide and lift with the shell off, individual nominal fastener envelopes, an Ø8 straight driver, tower retention, wheel leads and clearances, main-stack vendor components and upper-arm poses. It excludes full harness routing, stress, screw torque, durability, heat, optical calibration, electrical safety and dynamic stability. The assembly STEP is for review, not a print plate. `cad/step` has the three new prints; use the matching chassis and adapter together. Existing wheel mounts and official arm prints are not replaced.

The [print-check report](Print-findings.md) records the complete 13-rule A1 mini PETG +Z checks. The adapter has no failures and one inside-corner warning. Bambu Studio's 0.4 mm nozzle, 0.2 mm layer test slice estimates 7.48 g and 26 minutes without supports. The chassis slice estimates 106.92 g with supports; 12 warnings include a 0.86 mm thin-wall flag and caster bridge. **The one-piece shell has 65 fail-level findings** (32 floating regions, 33 overhangs). Bambu Studio completed two exploratory support slices: normal supports 582.54 g, tree supports 352.58 g. The tree slice logged floating-fill diagnostics. OpenGL thumbnails were unavailable. Check the layers manually; neither estimate qualifies a print. No physical assembly has been verified.

From `hardware/` with the engineering checkout and downloaded vendor STEP outside the repo:

```sh
D=design/explorations/ups-cowl
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts chassis ups_adapter body_shell
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_ups.py" /path/to/UPS_Module_3S.step
.venv-cad/bin/python -B "$D/test_study.py" -v
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-UPS-adapter.step
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/review.py"
```

Exit 1 from the checker denotes findings, not approval. `--reuse-unchanged` retains full matching reports including failures from the same checker setup. The display LOD uses fast-simplification; no display mesh is converted into a STEP. This branch does not publish to the installed build guide.

TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). Independent study, no vendor endorsement.
