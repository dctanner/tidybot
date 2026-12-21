# TidyBot · finned Gemini backplate and clip-on surround

**Mechanical study only. Not cleared for printing, charging or power-up.** The [structural mount](02-Layout.jpg) runs from the PCB stack to the rear of the Gemini as one print. The [surround](06-Camera-house.jpg) slides on last. It carries no camera load and has no screws or USB hole. Use the matching one-piece shell and chassis: the floor, electronics, caster and shoulder positions differ from main.

Open `Cowl-and-UPS.html` in a WebGL 2 browser. Choose **Backplate** to inspect the flush joint. Choose **Fit surround** and move the slider to zero, or watch `Fit-surround.mp4`. See also **Stack mount**, **Rear screws**, **USB exit**, **Hidden clips**, **Shell lift** and **Roof on bed**. The **UPS removal** slider and `UPS-removal.mp4` show the carrier sequence. Teal highlights the adapter and camera base. Purchased components are simplified.

## Flush rear face

The [finned backplate](01-One-piece-shell.jpg) is part of `camera_base.step`, not another cover. Its rear face and the rear rim of `camera_house.step` end at Y−33.95 mm. A 0.40 mm sliding seam follows the sides and both upper corners. The backplate is 90.10 mm wide and follows the surround’s inner contour with R5.05 upper corners. The surround, shell and PCB screw pattern are unchanged.

The 2.6 mm web has **13 through-slots in three banks (3 + 7 + 3)**. Each opening is 2.9 × 17 mm with semicircular ends, leaving 1.85 mm vertical fins on 4.75 mm centres. The open area is about 617 mm², excluding the lower cutout. Two solid islands retain the recessed buttons. Behind the slots there is 2.45 mm nominal clearance to the camera’s rear envelope. The slots provide a path for air, not a measured cooling improvement. Verify temperature with the real camera, shell and cable under sustained load.

## Hidden stack mount

`camera_base.step` retains the four original PCB lands and rails. Two integral saddles support the camera on level pads and secure its back with recessed screws. The left rail leaves a 6 mm path for the descending cable. On the right, a [vertical tower anchor](07-Tower-anchor.jpg) routes around the connector and bears on a boss in `chassis.step`. Use the two updated prints together. `camera_house.step` is just the removable surround.

The camera stays level, looking along −Y. The 95 × 30 mm front has two square lower corners. The camera face is recessed 1.3 mm.

| Section | Width × height | Corner radius |
|---|---:|---:|
| Gemini housing allowance | 90 × 25 | 5 |
| Inner surface | 90.90 × 25.90 | 5.45 |
| Outer front | 95 × 30 | 7.50 upper, square lower |

The nominal radial clearance is 0.45 mm. The 2.05 mm wrap has a continuous top and sides, a short front sill, and an open underside and rear. Its two integral 1.55 mm wide fingers have 0.6 mm root fillets. They lie underneath the camera and catch in the saddle recesses, hidden by the roof.

### Proposed assembly, power isolated

1. Start the frame 4 mm towards the nose to clear the shoulder servo. At 8 mm above the stack, slide back 4 mm, then lower `camera_base` onto the four 0.2 mm insulating shims above the inverted DDSM HAT. Use four M2.5 × 6 stack screws, 58 × 49 mm pattern. Confirm the right tab bears flat on the tower without board deflection. Drive one K30 3 × 8 mm countersunk plastic thread-former vertically down at X25.75, Y−5.85 into the tower's Ø2.5 × 6.4 mm blind pilot. Nominal entry through the 3.5 mm tab is 4.5 mm. Check actual head fit and retention on a coupon. Do not pull a misaligned tab down with the screw.
2. Seat the Gemini on both pads. Secure it from behind with two **slim M3 × 6 button heads** on 45 mm centres. The Ø3.4 through bores have Ø6.4 × 1.85 mm counterbores. A Ø5.7 × 1.65 mm head sits 0.20 mm below the rear face. The remaining 3.2 mm grip gives 2.8 mm nominal thread entry. Measure both tips through the printed mount: **3 mm maximum projection into the camera**. Check actual head dimensions, tool access and thread engagement.
3. Plug the compact USB-C elbow into the side socket and route the lead down through the rail relief. Keep it clear of the PCB, saddles and clip guides. The model stops near the PCB and does not establish a complete harness route.
4. Lower the shell vertically over the attached camera. The aperture is 0.55 mm clear of the mount and trim in nominal CAD. Fit the rocker only after lowering the shell.
5. **Fit the surround last.** Hold it level, open end towards the camera. Slide it straight back from the front. The short sill stops at the saddles and the fingers should return into their pockets. Do not press on the glass or force a jam. Pull evenly forward to remove it; the release ramps are untested. The camera and USB stay mounted.

The [Orbbec V2.0 CAD](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip) has a recessed **side-facing** receptacle about 25 mm behind the front. The elbow gauge allows only 8.5 mm from socket face to outer end, with a 5.6 × 11.6 mm rounded section and Ø4.5 lead. Measure the actual plug, bend and strain relief; a larger boot can block the surround.

## Upside-down print

The shell STEP cancels the roof pitch and inverts the part. **Keep the broad exterior roof on the bed.** The planar contact area is approximately 19,935 mm². The roof, all four walls and side hooks are one print. Print the structural mount on its PCB lands and the surround **front rim down**, with the fingers growing upwards. See [roof-down view and actual first-layer toolpaths](05-Inverted-shell.jpg).

| Part | Bed-oriented bounds, mm | PETG trial slice | Supports |
|---|---|---|---|
| `body_shell` | 168.00 × 169.81 × 98.20 | 195.19 g · 7 h 45 min | Off |
| `camera_house` | 95.00 × 30.00 × 36.35 | 15.08 g · 43 min | Off |
| `camera_base` | 102.85 × 64.85 × 38.37 | 16.67 g · 1 h 05 min | Off |
| `chassis` | 162.20 × 149.55 × 87.55 | 101.31 g · 4 h 31 min | On |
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

The Gemini housing face centre is (0, −69, 107.0) mm, not a measured optical centre. It is 1.1 mm higher than in the previous stack study to clear the roof lip during horizontal surround installation. Support and remove the upper arm for shell service. Remove the low rocker, keep the camera lead clear, release the side hooks and lift vertically over the UPS and camera. Fit the rocker after lowering the shell. Check cable service, optical coverage, charging access and cooling.

## UPS and insulation hold

The [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) sits horizontally with cells up. The 93 × 60 mm board is centred at Y53.1, underside Z71. The plate spans Z61.5–64.5. An open centre leaves the space beneath the electronics unobstructed. The [manufacturer STEP](https://files.waveshare.com/upload/3/38/UPS_Module_3Sstep.zip) has Ø3.1 holes, versus Ø3.0 in the wiki. The actual underside components, acrylic hardware, cables and cell fit are not fully modelled. Measure them. Do not modify the purchased board.

**Do not energise this configuration.** The lower kit frames and shield are omitted from the study. [Waveshare, Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) requires its acrylic insulating board before use. Air space, printed pads and a successful bench current test do not demonstrate equivalent protection. Resolve that requirement with the manufacturer or accommodate the specified insulation before use. Do not tie regulator outputs together.

## Evidence and reproduction

The [mechanical screen](cad/generated/mechanical-review.json) passed 1,193 nominal geometry checks. All 20 study tests passed, including vertical driver clearance, tower pilot geometry, rear-plane alignment and through-slot geometry. Both UPS countersinks cleared the straight driver envelope. Nominal adapter-to-wheel-connector distance was 2.445 mm; plug-to-PCB distance was 11.391 mm. The original motor cable bend remains only 0.70 mm above the floor. The UPS rear clearance is 0.50 mm, and the provisional upper guard has only 0.495 mm to the shell. Check the actual guard, leads, cells and spacers before committing to this height.

A separate spot check against Orbbec’s V2.0 STEP (SHA-256 `961a73e2a50331cdc291be19b2b395589f501903e730805591b2d34c1d1e0f81`) found no overlap between the 12 imported camera solids and the mount, surround or installed elbow gauge. The surround was also sampled at 10, 20, 30 and 38 mm forward travel. This does not qualify any actual cable or fastener.

The slide-on screen samples the installed shell, camera, screw heads, mount and elbow. Rigid overlap during insertion is confined to the two intended clip noses, requiring 0.45 mm outward travel per finger. No clash is present when seated. This is not a flex simulation. Test the clip roots, layer adhesion, insertion force, release and retention on a sample before fitting over electronics.

The screen also covers sampled shell lifts around the installed camera, carrier slide and lift with the shell off, individual nominal fastener envelopes, an Ø8 straight driver, tower retention, wheel leads and clearances, main-stack vendor components and upper-arm poses. It excludes full harness routing, stress, screw torque, durability, heat, optical calibration, electrical safety and dynamic stability. The assembly STEP is for review, not a print plate. `cad/step` contains the five individual prints; use the matching set together. Existing wheel mounts and official arm prints are not replaced.

The [13-rule print-check report](Print-findings.md) records no failures and 29 warnings. Of the 17 on the shell, 14 concern bevels near the bed. Check the local 0.87 mm section near a side snap, an inside junction and small faces. The chassis has 11 warnings including hole ceilings, a 35 mm caster bridge and a 0.62 mm thin section. The camera base and sleeve have no reported findings. The adapter retains one inside-corner warning.

Bambu Studio, A1 mini, 0.4 mm nozzle, 0.2 mm layers, PETG on textured PEI. For the shell trial, use the project shell profile with **Classic walls, three loops, 15% infill, supports off, no brim**. The 491-layer slice includes bridge and floating vertical shell paths around Z1.4–1.6 and Z69.6–70.8 mm. Inspect the openings, perimeter and side hooks in preview. The headless run omitted OpenGL thumbnails.

The camera mount and surround use four Arachne walls and 25% infill. On the mount, inspect the 26 mm span under the centre bank of vents and the slot ends. The splayed supports print upwards from the PCB rails. A 0.05 mm raster check of 68 central layers of the slots found a 2.9 mm open strip through each of the 13 channels in the toolpaths. Check for stringing and dimensional error on the actual part. A raster check of the three support-free trial slices at 0.10 mm per pixel found no disconnected layer regions without contact on the preceding layer. This checks connectivity, not individual path order, local overhang quality, adhesion or bridge sag. Nothing has been printed or physically verified.

From `hardware/` with the engineering checkout and downloaded vendor STEP outside the repo:

```sh
D=design/explorations/ups-cowl
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts chassis ups_adapter body_shell camera_house camera_base
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_ups.py" /path/to/UPS_Module_3S.step
.venv-cad/bin/python -B "$D/test_study.py" -v
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-Finned-Gemini.step
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/review.py"
```

Exit 1 from the checker denotes findings, not approval. `--reuse-unchanged` retains full matching reports including failures from the same checker setup. The display LOD uses fast-simplification; no display mesh is converted into a STEP. This branch does not publish to the installed build guide.

TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). Independent study, no vendor endorsement.
