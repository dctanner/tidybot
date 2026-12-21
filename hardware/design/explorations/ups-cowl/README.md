# TidyBot · stack-mounted Gemini and one-piece shell

**Mechanical study only. Not cleared for printing, charging or power-up.** The [exterior](01-One-piece-shell.jpg) is one solid from the sloped roof down to the front edge. There is no front panel, chassis apron, hinge or hatch. Use the matching chassis: the floor, electronics, caster and shoulder positions differ from main. The [camera housing](06-Camera-house.jpg) now bolts to an adapted version of the original PCB-stack holder. There are no external arms or tall camera posts. Only the housing projects through the camera opening.

Open `Cowl-and-UPS.html` in a WebGL 2 browser. Choose **Shell lift** and drag the slider to raise the enclosure around the fixed camera, or watch `Shell-lift.mp4`. See also **Roof on bed**, **Bench setup**, **Bare sleeve**, **Stack mount**, **Internal screws** and **Exploded**. The **UPS removal** slider and `UPS-removal.mp4` show the carrier sequence. Teal highlights the adapter and camera base; gold identifies service screws. Purchased components are simplified.

## Hidden stack mount

The [adapted frame](02-Layout.jpg) reuses the geometry of the original Gemini holder’s four PCB lands, head recesses, rails and cross-link. **The old print is not a drop-in part.** Its rear tower tie intersects the shifted shoulder and its uprights overlap the camera and new sleeve. `camera_base.step` replaces the tie and uprights with two low seats and leaves a cable relief in the left rail. The shell no longer needs clearance for external mounting tabs.

The camera stays level, looking along −Y. The 95 × 30 mm front has two square lower corners. The camera face is recessed 1.3 mm.

| Section | Width × height | Corner radius |
|---|---:|---:|
| Gemini housing allowance | 90 × 25 | 5 |
| Inner surface | 90.90 × 25.90 | 5.45 |
| Outer front | 95 × 30 | 7.50 upper, square lower |

The nominal radial clearance is 0.45 mm. The wrap is 2.05 mm thick except at the lower corners, two thickened screw lands and 3 mm back wall. Check the actual case and printed tolerances first.

### Proposed assembly, power isolated

1. Seat `camera_base` on the four original 0.2 mm insulating shims above the inverted DDSM HAT. Use the original four M2.5 × 6 stack screws, 58 × 49 mm pattern. Do not add collars or the former tower screw. The frame bears on the shims at the standoffs, not on solder tails. Check for board deflection, retention and vibration before use.
2. Set the **empty** `camera_house` on the two raised seats. Fit two K30 3 × 8 mm countersunk plastic thread-formers from inside, 45 mm apart. Each enters its Ø2.5 pilot by 5 mm. The heads sit 0.15 mm below the floor. Check with a short right-angle ratchet through the front: the model allows a Ø14 × 9 mm head, short bit and a ±8° swing. Verify the actual tool; do not force the print or flex the PCB.
3. Feed the slim 90° USB-C plug edge-on through the 6.8 × 18.6 mm rounded rear opening with the sleeve empty. Connect the camera outside the front. Guide the slack back while sliding the camera in. Seat only the jacket through the open rear notch into the Ø5.1 mm seat. The 4.25 mm throat assumes a flexible Ø4.5 mm jacket. Confirm compression on a coupon; stop if the jacket marks, kinks or strains the socket. The notch is not strain relief.
4. Secure the camera from behind with two M3 × 6 button heads on 45 mm centres. **3 mm maximum projection** into the camera; measure both tips through the actual back wall. Verify the cable clears the frame before fitting the shell.
5. Lower the shell vertically. The 0.55 mm nominal perimeter gap allows it to lift off while the Gemini and PCB mount stay in place. Two local rear reliefs clear the M3 heads. A 1 mm sideways shift can jam it.

The [Orbbec V2.0 CAD](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip) has a recessed **side-facing** receptacle about 25 mm behind the front. The rear opening is for feeding the lead, not a relocated receptacle. The elbow gauge allows only 8.5 mm from the socket face to its outer end, with a 5.6 × 11.6 mm rounded section. The 5.6 × 16 mm edge-on feed check is separate from the installed envelope. No particular cable, rotation during routing or bend radius has been qualified.

## Upside-down print

The shell STEP cancels the roof pitch and inverts the part. **Keep the broad exterior roof on the bed.** The planar contact area is approximately 20,109 mm². The roof, all four walls and side hooks are one print. The separate housing prints on its back wall. See [roof-down view and actual first-layer toolpaths](05-Inverted-shell.jpg).

| Part | Bed-oriented bounds, mm | PETG trial slice | Supports |
|---|---|---|---|
| `body_shell` | 168.00 × 169.81 × 98.20 | 195.61 g · 7 h 47 min | Off |
| `camera_house` | 95.00 × 31.10 × 34.30 | 26.45 g · 1 h 08 min | Off |
| `camera_base` | 86.30 × 54.70 × 8.62 | 5.99 g · 22 min | Off |
| `chassis` | 162.20 × 149.55 × 87.55 | 100.33 g · 4 h 26 min | On |
| `ups_adapter` | 112.20 × 66.35 × 9.50 | Unchanged, not resliced | — |

The shell has just 0.19 mm spare within the 170 mm design limit. Its nearest edge is 5.09 mm inside the 180 mm A1 mini bed, before any brim. Check actual bed exclusions, plate alignment, first layer, warping and bridge paths. The side snaps need 0.725 mm of deflection. In the sampled rigid lift at 1–4 mm, both interference volumes are confined to the intended 6 mm wide cams. This does not establish the actual release force or spring life.

## Two service screws for the UPS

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

Coordinates in mm, forward −Y, ground Z−2. The front PCB stack shifts 9.2 mm rearward from `main` at `5eeb77c`, keeping the mounting pattern and heights: Pi 5 underside Z36.5, two 20 mm tiers, servo HAT below the inverted DDSM HAT. The bracket retains the 1.2 mm lands above the four 0.2 mm shims. Fit the underside Pi fasteners before the retained front #2692 caster. There is no small rear caster. Verify actual balance and tipping stability.

The roof and shoulder rim share a 10.2866° pitch. The nose is one plane perpendicular to the roof below the R16 roll, leaning inward towards the floor. The R18 sides and R30 tail use the same 38° print lead-in. At Y0 the roof is Z104.2. The floor starts at Y−68.45; the front caster moves 12.45 mm rearward and 4.5 mm right to keep the recessed Pi screw accessible before the caster is installed. Recheck balance and arm reach. The lift axis runs along X at Y−0.08, Z121.72. Recalibrate before any operation.

The Gemini housing face centre is (0, −69, 105.9) mm, not a measured optical centre. Support and remove the upper arm for shell service. Remove the low rocker, keep the camera lead clear, release the side hooks and lift vertically over the UPS and camera. Fit the rocker after lowering the shell. Check cable service, optical coverage, charging access and cooling.

## UPS and insulation hold

The [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) sits horizontally with cells up. The 93 × 60 mm board is centred at Y53.1, underside Z71. The plate spans Z61.5–64.5. An open centre leaves the space beneath the electronics unobstructed. The [manufacturer STEP](https://files.waveshare.com/upload/3/38/UPS_Module_3Sstep.zip) has Ø3.1 holes, versus Ø3.0 in the wiki. The actual underside components, acrylic hardware, cables and cell fit are not fully modelled. Measure them. Do not modify the purchased board.

**Do not energise this configuration.** The lower kit frames and shield are omitted from the study. [Waveshare, Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) requires its acrylic insulating board before use. Air space, printed pads and a successful bench current test do not demonstrate equivalent protection. Resolve that requirement with the manufacturer or accommodate the specified insulation before use. Do not tie regulator outputs together.

## Evidence and reproduction

The [mechanical screen](cad/generated/mechanical-review.json) passed 1,133 nominal geometry checks. All 16 study tests and 15 selected production regression tests passed. Both UPS countersinks cleared the straight driver envelope. Nominal adapter-to-wheel-connector distance was 2.445 mm; plug-to-PCB distance was 11.391 mm. The original motor cable bend remains only 0.70 mm above the floor. The UPS rear clearance is 0.50 mm, and the provisional upper guard has only 0.495 mm to the shell. Check the actual guard, leads, cells and spacers before committing to this height.

A separate spot check against Orbbec’s V2.0 STEP (SHA-256 `961a73e2a50331cdc291be19b2b395589f501903e730805591b2d34c1d1e0f81`) found no overlap between the housing and the 12 imported camera solids. The installed elbow gauge cleared the recessed end; the two internal heads had about 0.67 mm clearance to the vendor case. This does not qualify any actual cable or fastener.

The screen covers sampled shell lifts around the installed camera, carrier slide and lift with the shell off, individual nominal fastener envelopes, an Ø8 straight driver, tower retention, wheel leads and clearances, main-stack vendor components and upper-arm poses. It excludes full harness routing, stress, screw torque, durability, heat, optical calibration, electrical safety and dynamic stability. The assembly STEP is for review, not a print plate. `cad/step` contains the five individual prints; use the matching set together. Existing wheel mounts and official arm prints are not replaced.

The [13-rule print-check report](Print-findings.md) records no failures and 37 warnings. Of the 25 on the shell, 22 concern bevels near the bed. Check the local 0.87 mm section near a side snap, an inside junction and small faces. The chassis has 11 warnings including hole ceilings, a 35 mm caster bridge and a 0.62 mm thin section. The camera base and sleeve have no reported findings. The adapter retains one inside-corner warning.

Bambu Studio, A1 mini, 0.4 mm nozzle, 0.2 mm layers, PETG on textured PEI. For the shell trial, use the project shell profile with **Classic walls, three loops, 15% infill, supports off, no brim**. The 491-layer slice includes bridge and floating vertical shell paths around Z1.4–1.6 and Z69.6–70.8 mm. Inspect the openings, perimeter and side hooks in preview. The headless run omitted OpenGL thumbnails.

The camera base and housing use four Arachne walls and 25% infill. A raster check of the three support-free trial slices at 0.10 mm per pixel found no disconnected layer regions without contact on the preceding layer. This checks connectivity, not individual path order, local overhang quality, adhesion or bridge sag. Nothing has been printed or physically verified.

From `hardware/` with the engineering checkout and downloaded vendor STEP outside the repo:

```sh
D=design/explorations/ups-cowl
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts chassis ups_adapter body_shell camera_house camera_base
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_ups.py" /path/to/UPS_Module_3S.step
.venv-cad/bin/python -B "$D/test_study.py" -v
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-Gemini-study.step
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/review.py"
```

Exit 1 from the checker denotes findings, not approval. `--reuse-unchanged` retains full matching reports including failures from the same checker setup. The display LOD uses fast-simplification; no display mesh is converted into a STEP. This branch does not publish to the installed build guide.

TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). Independent study, no vendor endorsement.
