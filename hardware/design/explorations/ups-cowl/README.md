# TidyBot · Diamond tower lock, flat UPS adapter and four-clip shell

**Mechanical review only. Not cleared for printing, charging or power-up.** The owner reports that the populated top board fits on 15 mm standoffs. This is a board fit check, not a complete robot or harness test.

Use the [lower stack](11-Low-stack.jpg) with the matching chassis and shell. The Pi and servo HAT stay on the original **20 mm lower** tier. Replace only the four upper posts with **15 mm M2.5 male–female** parts. The DDSM board, shims, camera mount, Gemini, trim, roof, tower socket and arm pivot all move down 5 mm. Use the matching contoured `camera_base` and `camera_house` for the V2.0 housing. The front Gemini screw stays horizontal. The rear tower now takes a tongue instead of a screw. Use the matching new chassis and carrier together. The caster, wheels and UPS stay at their original heights.

Open `Cowl-and-UPS.html` in a WebGL 2 browser. Choose **Rear clips** or **Side clips** for an underside view of each receiver. **Wheel guards**, **Diamond lock**, **Rear posts** and **Stack mount** show the other interfaces. The **UPS removal** and **Fit surround** sliders illustrate service motion; they do not simulate clip deformation or wire flex. The [assembly guide](guide/Assembly.md) covers the sequence.

## Low UPS carrier

The UPS board is nominally 10 mm lower than the high-carrier study. The 93 × 60 mm PCB sits horizontally at Y53.1. The printed rails are flat at Z55, with no printed stand-offs. The rails, short tongue, guards and side ears print as one piece on a flat underside. The former hanging flange, return and horizontal UPS screw are gone.

### Wire protection

Two [1.4 mm curved wire guards](10-Wire-guards.jpg) are integral to the holder. They follow the tyre profile from Y26.5 to Y61 and rise up to 21 mm above the flat rails. The nominal channel between the kit edge and each wall is 5.5 mm. The walls clear the reserved wheel sweep by 2.45 mm; the rear mounting ears are closer at 1.10 mm. The guards stop 0.5 mm short of the Ø8 mm driver envelope. Route wiring inboard and secure it separately: the ends and tops are open. Check slack, tyre motion and panel clearance physically before use.

### Kit acrylic and underside screws

Use the [supplied panel stack](09-UPS-panels.jpg) in the order shown in the [Waveshare exploded drawing](https://www.waveshare.com/img/devkit/accBoard/UPS-Module-3S/UPS-Module-3S-details-13.jpg). From below: 3 mm printed rails, one solid insulating panel, two open spacer frames, then the PCB and kit columns. Do not modify the acrylic. The panel profiles and three 2 mm thicknesses are allowances, **not measured kit dimensions**. That puts the PCB underside at Z61 and leaves 4 mm nominal interior space above the solid shield; check the tallest underside parts and solder joints.

The four M2.5 holes on the 86 × 46 mm pattern are Ø2.9 through, countersunk from below to Ø5.2 × 90°. An assumed Ø5.0 × 90° head seats 0.10 mm below the bottom. **Check the actual kit screws before printing.** Estimate thread entry as overall countersunk length minus 2.9 mm of printed grip, the measured acrylic stack and the PCB thickness. A 12 mm example with 6 mm of acrylic and 1.6 mm PCB gives only 1.5 mm of entry; this is a geometry gauge, not confirmation of adequate retention. Do not clamp if engagement is insufficient or the screws bottom out. Keep the insulating layers in place.

The [wheel connector guards](08-Wheel-wall.jpg) are part of the chassis. A straight 82 × 3 mm wall at Y26.3 rises 10 mm above the floor. It meets the stationary wheel brackets and ties both guards together. Each open channel ends in a ribbed Ø6.6 mm post, down from Ø8.8 mm. Only the plastic supports carry the carrier; the plugs do not.

The 35 mm flexible lead allowance keeps 3 mm straight, then follows an R14 bend aimed 55° rearwards from vertical. The connector is rigidly rotated and translated, not scaled. The real wire fanout, bend radius, mating plug and remaining harness are not qualified. Check for freedom from pinching, jacket stress and tyre contact before fitting the UPS.

### Two service screws and a rigid hook

A [single small diamond](03-Adapter.jpg) in the rear tower wall receives the 8 mm wide tongue. Its rounded opening measures 10.70 × 11.17 mm overall. The lower edges match the tongue; clearance above allows the retaining lip to enter and release. There are no projecting catches, crossbar or separate ledge. Use the matching chassis and holder together.

The [seated section](04-Service.jpg) shows two different contacts. Both lower tongue faces sit directly on the diamond, with 11.00 mm² of nominal bearing area per side. The downturned lip follows the inside wall taper and bears against it over 2.61 mm² on each side. Vertical engagement is 0.95 mm with no designed rearward gap. A simulated 0.01 mm straight pull produces interference without a preliminary slide. The two rear screws keep the holder seated. Do not rely on the lip alone.

The tray stays level during installation and release so the module does not tilt into the shoulder tower. A separate STEP spot check found 0.41 mm between the module and tower at the 0.32 mm inward nudge, and 0.38 mm minimum between the tongue and opening at the 1.5 mm raised position. Do not push the board against the tower. Zero nominal clearance at the seats is not proof of printed fit. Use inert parts to check seating and screw alignment, then check for play, binding, creep and whitening. Do not force the lip into a tight opening or tighten the screws to level a rocking tray.

| Interface | Nominal design |
|---|---|
| Tower | No screw. The tongue sits directly on the two lower diamond faces at about 46° to horizontal. The bottom of the tray remains at Z52. |
| Rear ears | Two vertical K30s at X±51.25, Y65.5 into the guard posts. Bearing height Z52. |
| Both rear screws | 3 × 8 mm countersunk plastic thread-formers, length including head. Proposed Ø5.5 mm, 90° head, Ø3.4 clearance and Ø2.5 × 6.4 blind pilots. Nominal entry 5 mm, spare 1.4 mm. Not M3 machine screws. |
| Module | Four included M2.5 countersunk screws from the underside of the printed rails into the kit assembly. These stay with the module during removal. |

1. Use a dummy module or an empty, disconnected board. Check panel alignment, solder clearance and guard space. Attach the board to the loose adapter on the bench. Do not modify the purchased PCB.
2. With power isolated, shell off and leads free, start level about 7 mm back and 1.5 mm above the seats. Feed the tongue through the diamond. Lower onto both slopes and the two posts. Draw back about 0.32 mm to seat the lip on the inner wall. Check that the rear holes align.
3. Support the carrier. Fit the two rear screws from above. Use a printed coupon first. Check pilot depth, retention and creep. Stop if a post cracks, turns white, flexes or lets a screw spin.
4. For [removal](UPS-removal.mp4), disconnect the leads and support the carrier. Remove both rear screws. Nudge the tray towards the tower by about 0.32 mm, raise it 1.5 mm, then slide back about 7 mm and lift clear. Keep it level. The wheels, panels and four kit fixings stay in place.

## Orbbec Gemini 335 V2.0 fit

Use only the **Gemini 335 V2.0 without front rubber feet**. The [manufacturer CAD index](https://doc.orbbec.com/documentation/Orbbec%20Gemini%20330%20Series%20Documentation/Download%20CAD%20Files%20%28Gemini%20330%20Series%29) identifies the [V2.0 ZIP](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip). `tools/validate_orbbec.py` accepts that ZIP or its unmodified 2024-11-07 STEP, verifies the STEP digest and checks the assembled print solids against all 12 camera solids, not the public display mesh. [Fit report](cad/generated/orbbec-fit.json).

- The [6 mm wide saddles](02-Layout.jpg) follow the curved underside for 15.75 mm. A cubic profile rises 0.825 mm towards the optics. The outside edges keep their clip reliefs. At 197 samples per saddle the nominal separation is under 0.007 mm. That describes the CAD, not printer accuracy. Check stiffness and rocking before fitting screws.
- The surround follows the V2 nose, rounded ends and widening body using a series of paired tangent arcs. Measured radial gaps at 370 points on the brow and rounded ends were 0.431–0.517 mm. Closest surface clearance is 0.420 mm. A 0.40 mm inset gauge and nested sections check the slide. All six optical reference surfaces clear the trim; this is not an optical-performance test.
- **Fit the camera first.** Do not feed the wider back through the narrow front opening. Fit the surround from the front only after connecting the cable and seating the shell. Never force the trim over the optics.
- The two M3 axes are at X±22.5, Z102. The STEP has tapped-hole core geometry, not a model of screw threads. Check the actual screw projection, connector reach, cable and printed fit. The elbow is only a boot gauge.

The public viewer and downloadable review assembly use an authored camera envelope. For an exact local assembly, use `assembly.py --gemini` as below. Keep the result outside this repository. Source models are not included in the downloads.

## Horizontal Gemini anchor

The [finned holder](02-Layout.jpg) uses four M2.5 lands on the rotated PCB stack. The right-hand rail bypasses P3/P4. The open space between the narrow ribs clears the H1 and DC1 pin ends. A short upright grows directly beside the rear PCB screw instead of a separate side arm. The [horizontal anchor](07-Tower-anchor.jpg) enters the front of the tower. The camera is held by two recessed M3 buttons; the [clip-on surround](06-Camera-house.jpg) carries no camera load.

1. Start the frame 4 mm towards the nose to clear the shoulder servo. At 8 mm above its seats, move back 4 mm and lower onto four 0.2 mm insulating shims above the inverted DDSM HAT. Use four M2.5 × 6 stack screws at 58 × 49 mm centres. Check for flat seating without board deflection.
2. Before installing the camera, drive a 3 × 8 mm K30 horizontally from the front through the −X peaked opening under the fins, at X−12.25, Z86.25. The 3.5 mm lug gives 4.5 mm nominal entry in a Ø2.5 × 6.4 mm pilot. Never draw a misaligned lug into place with the screw.
3. With the shell and trim off, lower the camera vertically onto both curved saddles, level with the rear mounting holes. Use two slim M3 × 6 buttons from behind on 45 mm centres. Ø3.4 through bores have Ø6.4 × 1.85 mm counterbores. A Ø5.7 × 1.65 mm head sits 0.20 mm below the face. The 3.2 mm grip gives 2.8 mm nominal entry. Measure both tips through the print: **3 mm maximum projection**.
4. The [Orbbec V2.0 drawing](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip) places the recessed side socket about 25 mm behind the front. Connect a compact USB-C elbow. The gauge projects 8.5 mm, with a 5.6 × 11.6 mm section and Ø4.5 lead. Route the lead down the open −X side, clear of the tilt servo and clips. Verify the actual connector and bend.
5. After the carrier checks, lower the shell vertically over the camera. The roof opening is nominally 0.55 mm clear. Keep both UPS panel fittings out of the shell during the drop. Slide the surround straight back from the front, open end first, without pressing on the glass. Stop if it jams. Pull evenly forward for service.

### Fins and surround

The [backplate](01-One-piece-shell.jpg) and surround end at Y−33.95 with a 0.40 mm seam. The 90.10 mm backplate follows the new shoulder curves and R9.05 end arcs. The 2.6 mm web now runs to the PCB mounting plane (robot Z76.176, print Z0), with a continuous 90.10 mm bottom edge. Three 9.5 mm wide peaked openings replace the unsupported 26 mm span. The 13 through-slots are 2.9 mm wide with semicircular ends. The middle seven are 17 mm high and the outer six are 31.52 mm high. The fins are 1.85 mm thick on 4.75 mm centres. Slot area is about 870 mm², excluding the three lower openings. The web stands 2.45 mm clear of the camera. Airflow and thermal performance are not measured.

The Gemini stays level looking along −Y. Its housing face centre is (0, −69, 102) mm, not a calibrated optical centre. The 95 × 30 mm maximum envelope retains the square lower landing corners. The front opening is now 86.60 × 21.82 mm with a 1.3 mm face recess. The crown and ends widen towards the rear, where the sleeve makes room for the USB elbow and meets the backplate. The moulded profile has a nominal 2.05 mm upper wall and a thicker sill below the face. The underside behind the sill and the rear are open. Two concealed 1.55 mm fingers have 0.6 mm root fillets. Nominal outward travel is 0.45 mm per finger. Test insertion force, layer strength and removal on a sample.

## Packaging and print trials

All coordinates in mm. Forward −Y, ground Z−2. The [Pi power input](14-Inward-USB.jpg) now faces the inside of the robot (+Y). The Pi, both HATs, cooler and lead allowances turn together through 180° in plan. The USB-A banks face −X. Board mounting holes are at X−5 and +53, Y−63.95 and −14.95. Use the matching chassis and camera base. Pi underside Z36.5, servo HAT top Z59.376, inverted DDSM mounting plane Z74.376 and camera mount bearing Z76.176. Keep the four thin insulating shims. The populated STEP models leave about 0.30 mm between J1 and TVS1. Check solder tails, board flex and actual connector clearance. Fit the lower fasteners before the front #2692 caster at X−3, Y−49.55. This keeps the front −X screw head inside the flange recess. There is no rear caster. Check balance, floor stiffness, tipping and reach under load.

The [shoulder opening](15-Tower-opening.jpg) is a single 42.8 × 34.8 mm rounded rectangle (R3.75) in the roof plane. There is no side cutout in the shell. Route the lead down through the existing notch in the chassis tower before lowering the shell. Keep the wire clear of the 0.55 mm side gap and check for pinching on the actual assembly.

The roof and shoulder share a 10.2866° pitch. The straight nose below the R16 roll is perpendicular to the roof. The R18 sides and R30 tail use a 38° print lead-in. At Y0 the roof is Z99.2. The lift axis runs along X at Y−0.08, Z116.72. Recalibrate before any operation. Keep the shell vertical during removal to avoid loading the camera.

### Inward Pi USB-C

The Pi manufacturer's STEP places the USB-C face at X45.3, Y−10.25, Z39.486. Its outward normal is +Y. A 12 × 7 mm elbow gauge projects 13 mm from the face and turns towards the centreline. Check the actual plug before installing the wheels. The camera USB-C elbow is a separate part. This checks mechanical space, not an approved supply or a complete harness.

### Rear controls

Use the [supplied UPS controls](13-Rear-controls.jpg) in two plain circular holes through the 2.4 mm rear wall, below the vents. Both centres are at Z42, 22 mm above the hem. Viewed from behind, the **Ø7.55 mm DC5521 jack** sits 9 mm left of centre (X+9) and the **Ø11.8 mm latching push-button** sits 9 mm right of centre (X−9). The pair is centred with 18 mm spacing. There is 8.325 mm of wall between the bores. No keyway, counterbore or added diameter allowance.

These are specified hole diameters, not measured accessory tolerances. The [Waveshare kit](https://www.waveshare.com/ups-module-3s.htm) supplies both leads. Use the optional `sample_ports.py` strip to check the holes in the shell’s print orientation. Dry-fit the threads and nuts on the loose shell. The models use provisional space for bodies and wire starts, not actual cable routes. Neither control can travel vertically past the installed UPS. Keep both clear for the shell drop and lift. Confirm access to the supplied retainers and lead ends with the shell seated; if blocked, stop rather than forcing the connectors or pinching the wires. Leave power disconnected.

### Four shell clips

[Watch the rear clip engage and release](Rear-clip.mp4). The moving section illustrates the clearance at one hook, not a spring simulation.

Use the matching **body shell and chassis**. The original side catches near the front stay in place. Two [rear hooks](12-Rear-clips.jpg) at X±59 sit behind the tyres, 118 mm apart. Their pads land on the stationary back rim at Z23, not on the springs, wheels or battery. The stem has 0.20 mm nominal clearance per side. Each hook catches 0.65 mm under a 1.85 mm wide spring with 0.10 mm vertical play. The close fit limits rocking without deliberately preloading the PETG. It is not a promise of a rattle-free fit.

The four receiver springs are part of **the chassis only**. The two rear receivers span 19.05 mm from the closed slot end to the free tip and move towards the back. The two side receivers span 15.00 mm, flex inwards and have a maximum nominal catch depth of 0.725 mm. The side bearing face tapers towards the root to reduce the travel needed there. Both spring types have rounded slot ends. The shell itself, its seating pads and the separate camera clips are unchanged.

Use `tools/sample_pair.py` to cut 1:1 fit pairs from the released STEPs, one for each receiver type. The `tower` option makes an additional sample of the UPS diamond and lip. The small samples check local engagement only, not alignment of the complete assembly. Keep the supplied bed orientations and test at 100% scale. The isolated side hook has a local thin-section warning (0.69 mm on the sample STEP); inspect the tip and return edge in the slicer. Check recovery and release force on prints. A short test piece will not reproduce full chassis stiffness or shell warp.

- With power isolated and the arm, both rear controls and trim off, lower the shell vertically and align all four hooks. Verify each return from underneath. Test on bare printed parts before fitting electronics.
- To remove, disconnect the harness, support and remove the arm, withdraw both rear fittings and take off the trim. Reach through the access opening just inboard of each rear hook with a blunt flat tool. Move the spring towards the rear wall. The CAD allows a 1.5 × 2 mm tool tip. Release each side spring inwards. Hold the four catches clear for the first 5 mm of vertical lift. Stop if a spring binds or the shell twists.
- The rigid sweep has no overlap at rest. The intended contacts at partial engagement are confined to the four cams. Curved clearance gauges with 1.16 mm rear and 1.40 mm side tip travel clear the hooks in the sampled poses. These are geometric envelopes, not predicted deflections or push instructions. This does not establish release force, retention, creep or fatigue life. Check the return edges, tool access, spring recovery and simultaneous release on a print.

The [roof-down shell](05-Inverted-shell.jpg) has approximately 20,033 mm² of planar bed contact. Its nearest edge is 5.09 mm inside the A1 mini bed. Check actual exclusions, warp and adhesion. The 468-layer support-free trial showed no disconnected regions without prior support at 0.083 mm raster resolution. Inspect the cam ledges for sag.

| Part | Bed-oriented bounds, mm | PETG estimate | Supports |
|---|---|---|---|
| `body_shell` | 168.00 × 169.81 × 93.58 | 188.57 g · 7 h 36 min | Off |
| `camera_house` | 95.00 × 30.00 × 36.35 | 16.18 g · 46 min | Off |
| `camera_base` | 105.05 × 54.60 × 38.37 | 14.83 g · 1 h 02 min | Off |
| `chassis` | 162.20 × 149.55 × 82.55 | 99.68 g · 4 h 22 min | On |
| `ups_adapter` | 109.50 × 63.50 × 24.00 | 8.87 g · 38 min | Off |

Bambu Studio, A1 mini, textured PEI, 0.4 mm nozzle, 0.2 mm layers. Keep the shell roof down and the surround front rim down. Print the one-piece camera base with both the PCB lands and rear edge flat on the bed. Four Arachne walls, 25% infill, no brim or supports in the trial. The 192-layer screen at 0.05 mm raster resolution found no disconnected islands without prior support. Inspect the M3 hole ceilings, arch tips and thin fins in the slicer. The holder uses 1.34 g less PETG than the earlier 16.17 g slice. Print the UPS adapter **flat underside down**, guard walls up. Nominal planar bed contact is 2,101 mm². The support-free trial used four Classic walls, 25% infill and no brim. The previous angled adapter was 11.57 g and 56 minutes. Inspect the hook, countersinks, guard tips and layer bonding. The adapter showed no disconnected regions in 120 layers at 0.0625 mm raster resolution. The chassis still requires supports elsewhere. The trial toolpaths around the diamond opening showed no bridge or support paths and no floating islands. This does not assess overhang quality, sag or adhesion.

## Holds and evidence

**Check the harness with the actual 15 mm tier.** The former 16 mm first-bend envelopes crossed the opposite HAT. `tools/cad_tier.py` models shorter side exits for P3/P4 and H2, a compact lower USB body and an outboard turn for the lower power lead. These are design clearances, not qualified plugs. Do not trap the wires between boards or force a bend.

**Do not energise this assembly.** The [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) study includes allowances for the lower kit panels. [Waveshare Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) calls for its acrylic insulating board before use. Confirm actual panel fit, coverage, safe screw reach and insulation before use. The [manufacturer STEP](https://files.waveshare.com/upload/3/38/UPS_Module_3Sstep.zip) lacks full underside and wiring detail. Do not join regulator outputs.

The [mechanical screen](cad/generated/mechanical-review.json) records nominal clearance and fastener checks. See the individual checks and 34 study tests, including fixed pad contact, lateral restraint, rear retention, spring spans and release gauges. The withdrawal screen samples 46 positions with the panel and board envelope and four kit screws, not a continuous sweep or a harness test. Model gaps include 0.70 mm under the lead, 0.79 mm from lead to bracket, 1.10 mm between carrier ear and reserved wheel sweep, 3.75 mm to the stationary bracket, 14.09 mm from connector to PCB and 0.50 mm to the rear shell. Check actual plugs, wire routing and tolerances. These are geometry checks, not validation of flex, torque, shock, fatigue, cooling, insulation, stability or operation.

The [13-rule print report](Print-findings.md) records zero failures and 34 warnings. The shell has 17 including first-layer bevels and a 0.87 mm local section. The chassis has 11 including hole ceilings, a 35 mm bridge and a 0.62 mm section. The chassis also has a small-face warning. The adapter has six bed-bevel warnings: the two lower tongue slopes and four underside M2.5 countersinks. Check for first-layer spread and confirm the heads seat flush. The Gemini base and surround have no reported findings. Nothing has been physically printed or qualified.

## Reproduction

From `hardware/` in the engineering checkout, with the original UPS STEP outside the repo:

```sh
D=design/explorations/ups-cowl
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts chassis camera_base camera_house body_shell ups_adapter
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_ups.py" /path/to/UPS_Module_3S.step
.venv-cad/bin/python -B "$D/tools/validate_orbbec.py" /path/to/Orbbec-V2.zip
.venv-cad/bin/python -B "$D/test_study.py" -v
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-Clean-Roof.step
# Optional, private only:
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-V2-Clean-Roof.step --gemini /path/to/Orbbec-V2.zip
.venv-cad/bin/python -B "$D/tools/sample_ports.py" /tmp/ups-port-fit
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location rear
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location side
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location tower
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/review.py"
.venv-cad/bin/python -B tools/textcad.py guide generate
.venv-cad/bin/python -B tools/textcad.py guide verify
```

The assembly STEP is for review, not a plate. The five `cad/step` files are separate prints; use matching revisions. Purchased models are simplified in the viewer and assembly. TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). No vendor endorsement.
