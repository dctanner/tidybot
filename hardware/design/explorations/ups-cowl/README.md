# TidyBot · Square rear wheel braces, snug shoulder seat and flush wheel bolts

**Mechanical review only. Not cleared for printing, charging or power-up.** The owner reports that the populated top board fits on 15 mm standoffs. This is a board fit check, not a complete robot or harness test.

Use the **5 mm wheel feet** with the 42 mm pitch chassis. The revised tower pocket and the thicker feet can be tried independently. The camera holder, shell, clip-on camera surround and UPS adapter are unchanged. The [PCB stack](11-Low-stack.jpg) is 4 mm farther left when viewed from the front, without moving the camera. The Pi and servo HAT stay on the original **20 mm lower** tier. Replace only the four upper posts with **15 mm M2.5 male–female** parts. The DDSM board, shims, camera mount, Gemini, trim, roof, tower socket and arm pivot all move down 5 mm. Use the matching contoured `camera_base` and `camera_house` for the V2.0 housing. The front Gemini screw stays horizontal. The rear tower pilot takes the horizontal UPS screw. Use the matching new chassis and carrier together. The caster, wheels and UPS stay at their original heights.

Open `Cowl-and-UPS.html` in a WebGL 2 browser. Choose **Rear clips** or **Side clips** for an underside view of each receiver. **Wheel guards**, **UPS screw**, **Rear posts** and **Stack mount** show the other interfaces. The **UPS removal** and **Fit surround** sliders illustrate service motion; they do not simulate clip deformation or wire flex. The [assembly guide](guide/Assembly.md) covers the sequence.

## Open wheel feet

The [wheel brackets](16-Socket-access.jpg) have exposed horizontal seats instead of captive slots. Each foot is 5 mm thick with a 1 mm root radius. The four Ø3.4 floor holes are at X±47, Y13 and Y55 (42 mm pitch). The mounting face, axle, two keyed stops, cable throat and three KA2.5 × 12 hub fixings on each side are unchanged.

1. Fit the keyed bracket to its stationary hub on the bench. Secure the three countersunk hub screws before dressing the lead. Never substitute the M3 floor screws here.
2. With the UPS and shell off, insert each wheel assembly from outboard and align its feet. Fit two **M3 × 12 button heads per side from below**. Fit the DIN 985 locknuts on top, metal bearing face down and nylon up.
3. Hold each nut with a **5.5 mm socket** and turn the 2 mm hex key underneath. The model reserves Ø11 mm for 80 mm straight above each seat. The tightest lateral clearance to the chassis is 1.50 mm at the rear guard. The socket clears the tyre sweep by 3.35 mm. The 3 mm floor, 5 mm foot and 4 mm locknut use the full 12 mm screw length, without washers. The nut and tip end at Z32: **zero nominal projection**. There is no spare thread length for tolerances. Check actual thread reach, socket OD and that the nut sits flat. A flush end alone does not prove full threads engage the nylon, especially with a chamfered tip. Stop for incomplete nylon engagement or crushing of the foot. Remove the UPS for service access.

## Shoulder servo fit

The [STS3215 seat](17-Servo-seat.jpg) is 31.6 × 24.6 mm in the pitched tower frame. Each of the four case walls moves inward 0.25 mm, reducing each overall span by 0.50 mm. The 18.05 mm seat depth, tilt, arm axis, exterior, rib and cover reliefs, cable notch and M2 axes remain fixed. The four side screws retain 2.2 mm clamp lands.

The nominal 31.8 × 24.8 mm case has **0.10 mm interference per side**. The STEP screen checks that all rigid overlap lies inside those four wall bands, including during insertion along the pitched axis. This is not a clearance fit or a prediction of insertion force. Printed dimensions, case tolerances and deflection determine fit. Do not pull the servo down with its screws.

Use `tools/sample_servo.py` for a 1:1 test of the pocket before printing the chassis. Print the sample as supplied, at 100%, with the same supported chassis profile. Its central push-out opening is for removing the servo and is not in the chassis. Dry-fit unpowered, aligning the rib, cover and leads. Stop for binding, whitening or cracking. The sample cannot reproduce the stiffness or shrinkage of the complete chassis. Its seven bed-bevel warnings are at the cut bottom; inspect the first layers. The trial slice used 12.88 g in about 42 minutes.

## Low UPS carrier

The UPS board is nominally 10 mm lower than the high-carrier study. The 93 × 60 mm PCB sits horizontally at Y53.1. The printed rails are flat at Z55, with no printed stand-offs. The rails, upright, guards and side ears print as one piece on a flat underside.

### Wire protection

Two [1.4 mm curved wire guards](10-Wire-guards.jpg) are integral to the holder. They follow the tyre profile from Y26.5 to Y61 and rise up to 21 mm above the flat rails. The nominal channel between the kit edge and each wall is 5.5 mm. The walls clear the reserved wheel sweep by 2.45 mm; the rear mounting ears are closer at 1.10 mm. The guards stop 0.5 mm short of the Ø8 mm driver envelope. Route wiring inboard and secure it separately: the ends and tops are open. Check slack, tyre motion and panel clearance physically before use.

### Kit acrylic and underside screws

Use the [supplied panel stack](09-UPS-panels.jpg) in the order shown in the [Waveshare exploded drawing](https://www.waveshare.com/img/devkit/accBoard/UPS-Module-3S/UPS-Module-3S-details-13.jpg). From below: 3 mm printed rails, one solid insulating panel, two open spacer frames, then the PCB and kit columns. Do not modify the acrylic. The panel profiles and three 2 mm thicknesses are allowances, **not measured kit dimensions**. That puts the PCB underside at Z61 and leaves 4 mm nominal interior space above the solid shield; check the tallest underside parts and solder joints.

The four M2.5 holes on the 86 × 46 mm pattern are Ø2.9 through, countersunk from below to Ø5.2 × 90°. An assumed Ø5.0 × 90° head seats 0.10 mm below the bottom. **Check the actual kit screws before printing.** Estimate thread entry as overall countersunk length minus 2.9 mm of printed grip, the measured acrylic stack and the PCB thickness. A 12 mm example with 6 mm of acrylic and 1.6 mm PCB gives only 1.5 mm of entry; this is a geometry gauge, not confirmation of adequate retention. Do not clamp if engagement is insufficient or the screws bottom out. Keep the insulating layers in place.

The [wheel braces](08-Wheel-wall.jpg) are part of the chassis, not the detachable brackets. Next to each rear foot, a flat-topped wall runs from the inner guard to the wheel bracket at 90°, parallel to the forward cross-wall. It spans Y44–47 and rises 5 mm above the floor to Z28. The end bears against 15 mm² of the bracket in CAD. Pass the lead **over** the brace; the dressed lead gauge has at least 1.16 mm of clearance throughout a 50 mm lateral approach. Check the real cable bend during installation.

Both full-width walls are continuous. The forward 82 × 3 mm wall at Y26.3 rises 10 mm above the floor. It joins the stationary brackets and merges into the tower foot across 32 mm. The 2.2 mm thick rear wall runs continuously between the Ø6.6 mm posts. It rises 11 mm at the guard returns and 8.8 mm centrally, leaving 1.2 mm to the rear push-button allowance. Both walls are intended to resist floor flex; check actual deflection and layer integrity under load. Keep the plugs out of the load path.

The 35 mm flexible lead allowance keeps 3 mm straight, then follows an R14 bend aimed 55° rearwards from vertical. The connector is rigidly rotated and translated, not scaled. The real wire fanout, bend radius, mating plug and remaining harness are not qualified. Check for freedom from pinching, jacket stress and tyre contact before fitting the UPS.

### Horizontal tower screw and two rear screws

The [adapter upright](03-Adapter.jpg) is 11 mm wide, 3 mm thick and 22.5 mm high with rounded top corners. Its flat face fits a recess in the tower at Y19.5. The Ø3.4 clearance hole is centred at X0, Z70, **18 mm above the flat underside**. A Ø5.5 × 90° countersink with a 0.2 mm recess leaves the head clear of the UPS base. The tower is locally thickened inside to back the blind pilot. No hook or ledge is needed.

[Fit the base first](04-Service.jpg). The horizontal screw goes in across the empty battery bays. The official UPS STEP is a single filled envelope; it cannot validate the empty holder. A Ø8 mm driver allowance clears the illustrative holder floor by 1.4 mm. Check actual dividers, contacts and tool access before tightening. The cells obscure the screw. Use only inert gauges for this study.

| Interface | Nominal design |
|---|---|
| Tower | One horizontal 3 × 8 mm K30 from the rear. Ø2.5 × 6.4 mm blind pilot. Nominal entry 5.2 mm, spare depth 1.2 mm. |
| Rear ears | Two vertical K30s at X±51.25, Y65.5 into the guard posts. Bearing height Z52. |
| Both rear screws | 3 × 8 mm countersunk plastic thread-formers, length including head. Proposed Ø5.5 mm, 90° head, Ø3.4 clearance and Ø2.5 × 6.4 blind pilots. Nominal entry 5 mm, spare 1.4 mm. Not M3 machine screws. |
| Module | Four included M2.5 countersunk screws from the underside of the printed rails into the kit assembly. These stay with the module during removal. |

1. Use a dummy module or an empty, disconnected board. Check panel alignment, solder clearance and guard space. Attach the board to the loose adapter on the bench. Do not modify the purchased PCB.
2. With power isolated, shell off and leads free, start level 4 mm back. Lower the assembly to post height, slide forward to the tower and align the rear holes. Support the tray; do not use screws to draw it into position.
3. Fit the horizontal tower screw, then the two vertical rear screws. Check seating, retention and creep. Stop for cracking, whitening or spinning threads. Only then fit the inert cells and top cover.
4. For [removal](UPS-removal.mp4), isolate and disconnect, remove the cover and inert cells and support the tray. Remove both rear screws and the tower screw. Slide back 4 mm, then lift straight up. Leave the UPS base, acrylic and four kit screws on the tray.

## Orbbec Gemini 335 V2.0 fit

Use only the **Gemini 335 V2.0 without front rubber feet**. The [manufacturer CAD index](https://doc.orbbec.com/documentation/Orbbec%20Gemini%20330%20Series%20Documentation/Download%20CAD%20Files%20%28Gemini%20330%20Series%29) identifies the [V2.0 ZIP](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip). `tools/validate_orbbec.py` accepts that ZIP or its unmodified 2024-11-07 STEP, verifies the STEP digest and checks the assembled print solids against all 12 camera solids, not the public display mesh. [Fit report](cad/generated/orbbec-fit.json).

- The [4 mm wide saddles](02-Layout.jpg) follow the curved underside for 15.75 mm. Each inner edge is 2 mm farther out, at |X|24.5. The outer edges stay at |X|28.5, so the lower clips keep their positions. A cubic profile rises 0.825 mm towards the optics. The lower clip recesses sit below the curved surfaces, leaving the full contact width. At 205 samples per saddle the nominal separation is under 0.007 mm. That describes the CAD, not printer accuracy. Check stiffness and rocking before fitting screws.
- The surround follows the V2 nose, rounded ends and widening body using a series of paired tangent arcs. Measured radial gaps at 370 points on the brow and rounded ends were 0.431–0.517 mm. Closest surface clearance is 0.420 mm. A 0.40 mm inset gauge and nested sections check the slide. All six optical reference surfaces clear the trim; this is not an optical-performance test.
- **Fit the camera first.** Do not feed the wider back through the narrow front opening. Fit the surround from the front only after connecting the cable and seating the shell. Never force the trim over the optics.
- The two M3 axes are at X±22.5, Z102. The STEP has tapped-hole core geometry, not a model of screw threads. Check the actual screw projection, connector reach, cable and printed fit. The elbow is only a boot gauge.

The public viewer and downloadable review assembly use an authored camera envelope. For an exact local assembly, use `assembly.py --gemini` as below. Keep the result outside this repository. Source models are not included in the downloads.

## Horizontal Gemini anchor

The [finned holder](02-Layout.jpg) uses four M2.5 lands on the rotated PCB stack. The right-hand rail bypasses P3/P4. Three underside reliefs clear the shifted J4, H1 and DC1 pin ends. The left driver opening follows the tower pilot; its sloping inner corner grows out from the adjacent solid web. A short upright grows directly beside the rear PCB screw instead of a separate side arm. The [horizontal anchor](07-Tower-anchor.jpg) enters the front of the tower. The camera is held by two recessed M3 buttons; the [clip-on surround](06-Camera-house.jpg) carries no camera load.

1. Start the frame 4 mm towards the nose to clear the shoulder servo. At 8 mm above its seats, move back 4 mm and lower onto four 0.2 mm insulating shims above the inverted DDSM HAT. Use four M2.5 × 6 stack screws at 58 × 49 mm centres. Check for flat seating without board deflection.
2. Before installing the camera, drive a 3 × 8 mm K30 horizontally from the front through the −X peaked opening under the fins, at X−16.25, Z84.5. The 3.5 mm lug gives 4.5 mm nominal entry in a Ø2.5 × 6.4 mm pilot. Never draw a misaligned lug into place with the screw.
3. With the shell and trim off, lower the camera vertically onto both curved saddles, level with the rear mounting holes. Use two slim M3 × 6 buttons from behind on 45 mm centres. Ø3.4 through bores have Ø6.4 × 1.85 mm counterbores. A Ø5.7 × 1.65 mm head sits 0.20 mm below the face. The 3.2 mm grip gives 2.8 mm nominal entry. Measure both tips through the print: **3 mm maximum projection**.
4. The [Orbbec V2.0 drawing](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini2%26Gemini335_CAD_Files_V2.0.zip) places the recessed side socket about 25 mm behind the front. Connect a compact USB-C elbow. The gauge projects 8.5 mm, with a 5.6 × 11.6 mm section and Ø4.5 lead. Route the lead down the open −X side, clear of the tilt servo and clips. Verify the actual connector and bend.
5. After the carrier checks, lower the shell vertically over the camera. The roof opening is nominally 0.55 mm clear. Keep both UPS panel fittings out of the shell during the drop. Slide the surround straight back from the front, open end first, without pressing on the glass. Stop if it jams. Pull evenly forward for service.

### Fins and surround

The [backplate](01-One-piece-shell.jpg) and surround end at Y−33.95 with a 0.40 mm seam. The 90.10 mm backplate follows the new shoulder curves and R9.05 end arcs. The 2.6 mm web now runs to the PCB mounting plane (robot Z76.176, print Z0), with a continuous 90.10 mm bottom edge. Three 9.5 mm wide peaked openings replace the unsupported 26 mm span. The 13 through-slots are 2.9 mm wide with semicircular ends. The middle seven are 17 mm high and the outer six are 31.52 mm high. The fins are 1.85 mm thick on 4.75 mm centres. Slot area is about 870 mm², excluding the three lower openings. The web stands 2.45 mm clear of the camera. Airflow and thermal performance are not measured.

The Gemini stays level looking along −Y. Its housing face centre is (0, −69, 102) mm, not a calibrated optical centre. The 95 × 30 mm maximum envelope retains the square lower landing corners. The front opening is now 86.60 × 21.82 mm with a 1.3 mm face recess. The crown and ends widen towards the rear, where the sleeve makes room for the USB elbow and meets the backplate. The moulded profile has a nominal 2.05 mm upper wall and a thicker sill below the face. The underside behind the sill and the rear are open. The [four concealed catches](06-Camera-house.jpg) are integral to the surround. Use the matching holder: the two prints are a pair.

- **Lower pair:** Each finger is 2.25 mm wide and 2.05 mm thick, with a 0.6 mm root fillet. The 1.2 mm long nose flat, sloped upper face and retaining ramp fit the pocket below the saddle. The finger sits directly on its shelf and the front sill meets two solid toe stops. Nominal outward travel is 0.45 mm per side.
- **Rear pair:** The inside of each skirt carries a small tapered snap, centred at Z95.6. Its 2.64 × 4.5 mm contact flat engages a matching 0.33 mm recess in the thickened backplate edge. The longer entry ramp faces the rear. No external slots, wings or extra fasteners. The swept detent envelopes clear the official V2 solids by at least 0.45 mm and the elbow gauge by 1.02 mm.
- **Fit:** The clips have zero nominal play, not a press fit. There is no overlap at rest. Each socket resists a 0.01 mm rigid displacement in either vertical or fore–aft direction and an inward lateral shift. The opposite clip constrains the other side. The 0.40 mm perimeter seam is not clip travel. The slide check permits contact only at the cam noses; it does not simulate bending. Dry-fit the empty pair before loading the camera. Check for rocking, excessive force, cracks and whitening. Do not force tight prints or pry against the optics.

## Packaging and print trials

All coordinates in mm. Forward −Y, ground Z−2. The [Pi power input](14-Inward-USB.jpg) now faces the inside of the robot (+Y). The Pi, both HATs, cooler and lead allowances turn together through 180° in plan. The USB-A and Ethernet ports face −X; the owner reports measuring room on that side. The whole stack shifts 4 mm towards −X, including both tiers, shims and fasteners. Board mounting holes are at X−9 and +49, Y−63.95 and −14.95. The Gemini remains at X0. Use the matching chassis and camera base. Pi underside Z36.5, servo HAT top Z59.376, inverted DDSM mounting plane Z74.376 and camera mount bearing Z76.176. Keep the four thin insulating shims. The populated STEP models leave about 0.30 mm between J1 and TVS1. Check solder tails, board flex and actual connector clearance. Fit the lower fasteners before the front #2692 caster at X−3, Y−49.55. The front −X screw bore crosses the edge of the caster recess; check seating before fitting the caster. There is no rear caster. Check balance, floor stiffness, tipping and reach under load.

The [shoulder opening](15-Tower-opening.jpg) is a single 42.8 × 34.8 mm rounded rectangle (R3.75) in the roof plane. There is no side cutout in the shell. Route the lead down through the existing notch in the chassis tower before lowering the shell. Keep the wire clear of the 0.55 mm side gap and check for pinching on the actual assembly.

The roof and shoulder share a 10.2866° pitch. The straight nose below the R16 roll is perpendicular to the roof. The R18 sides and R30 tail use a 38° print lead-in. At Y0 the roof is Z99.2. The lift axis runs along X at Y−0.08, Z116.72. Recalibrate before any operation. Keep the shell vertical during removal to avoid loading the camera.

### Inward Pi USB-C

The physical build uses UPS 5 V output → Pi USB-C power input and a separate USB link to each driver. Both GPIO headers are unmated. The Pi power port faces +Y towards the interior. A slim or straight plug is intended; the orange elbow and short free lead are illustrative, not connector requirements. The camera USB-C elbow is a separate part. This checks mechanical space, not an approved supply or a complete harness.

### Rear controls

Use the [supplied UPS controls](13-Rear-controls.jpg) in two plain circular holes through the 2.4 mm rear wall, below the vents. Both centres are at Z42, 22 mm above the hem. Viewed from behind, the **Ø7.55 mm DC5521 jack** sits 9 mm left of centre (X+9) and the **Ø11.8 mm latching push-button** sits 9 mm right of centre (X−9). The pair is centred with 18 mm spacing. There is 8.325 mm of wall between the bores. No keyway, counterbore or added diameter allowance.

These are specified hole diameters, not measured accessory tolerances. The [Waveshare kit](https://www.waveshare.com/ups-module-3s.htm) supplies both leads. Use the optional `sample_ports.py` strip to check the holes in the shell’s print orientation. Dry-fit the threads and nuts on the loose shell. The models use provisional space for bodies and wire starts, not actual cable routes. Neither control can travel vertically past the installed UPS. Keep both clear for the shell drop and lift. Confirm access to the supplied retainers and lead ends with the shell seated; if blocked, stop rather than forcing the connectors or pinching the wires. Leave power disconnected.

### Four shell clips

[Watch the rear clip engage and release](Rear-clip.mp4). The moving section illustrates the clearance at one hook, not a spring simulation.

Use the matching **body shell and chassis**. The original side catches near the front stay in place. Two [rear hooks](12-Rear-clips.jpg) at X±59 sit behind the tyres, 118 mm apart. Their pads land on the stationary back rim at Z23, not on the springs, wheels or battery. The stem has 0.20 mm nominal clearance per side. Each hook catches 0.65 mm under a 1.85 mm wide spring with 0.10 mm vertical play. The close fit limits rocking without deliberately preloading the PETG. It is not a promise of a rattle-free fit.

The four receiver springs are part of **the chassis only**. The two rear receivers span 19.05 mm from the closed slot end to the free tip and move towards the back. The two side receivers span 15.00 mm, flex inwards and have a maximum nominal catch depth of 0.725 mm. The side bearing face tapers towards the root to reduce the travel needed there. Both spring types have rounded slot ends. The shell itself, its seating pads and the separate camera clips are unchanged.

Use `tools/sample_pair.py` to cut 1:1 fit pairs from the released STEPs, one for each receiver type. The `tower` option makes an additional sample of the UPS upright and pilot. Its sample-only plinth replaces the rest of the chassis; inspect the cropped side edge (0.90 mm warning). The small samples check local engagement only, not alignment of the complete assembly. Keep the supplied bed orientations and test at 100% scale. The isolated side hook has a local thin-section warning (0.69 mm on the sample STEP); inspect the tip and return edge in the slicer. Check recovery and release force on prints. A short test piece will not reproduce full chassis stiffness or shell warp.

- With power isolated and the arm, both rear controls and trim off, lower the shell vertically and align all four hooks. Verify each return from underneath. Test on bare printed parts before fitting electronics.
- To remove, disconnect the harness, support and remove the arm, withdraw both rear fittings and take off the trim. Reach through the access opening just inboard of each rear hook with a blunt flat tool. Move the spring towards the rear wall. The CAD allows a 1.5 × 2 mm tool tip. Release each side spring inwards. Hold the four catches clear for the first 5 mm of vertical lift. Stop if a spring binds or the shell twists.
- The rigid sweep has no overlap at rest. The intended contacts at partial engagement are confined to the four cams. Curved clearance gauges with 1.16 mm rear and 1.40 mm side tip travel clear the hooks in the sampled poses. These are geometric envelopes, not predicted deflections or push instructions. This does not establish release force, retention, creep or fatigue life. Check the return edges, tool access, spring recovery and simultaneous release on a print.

The [roof-down shell](05-Inverted-shell.jpg) has approximately 20,033 mm² of planar bed contact. Its nearest edge is 5.09 mm inside the A1 mini bed. Check actual exclusions, warp and adhesion. The 468-layer support-free trial showed no disconnected regions without prior support at 0.083 mm raster resolution. Inspect the cam ledges for sag.

| Part | Bed-oriented bounds, mm | PETG estimate | Supports |
|---|---|---|---|
| `body_shell` | 168.00 × 169.81 × 93.58 | 188.57 g · 7 h 36 min | Off |
| `camera_house` | 95.00 × 30.00 × 36.35 | 16.27 g · 47 min | Off |
| `camera_base` | 101.05 × 54.60 × 38.37 | 14.36 g · 1 h 01 min | Off |
| `chassis` | 162.20 × 149.55 × 82.55 | 101.81 g · 4 h 30 min | On |
| `wheel_mount_left` | 25.25 × 52.00 × 14.00 | 7.30 g · 24 min | Off |
| `wheel_mount_right` | 25.25 × 52.00 × 14.00 | 7.29 g · 24 min | Off |
| `ups_adapter` | 109.50 × 60.50 × 24.00 | 9.34 g · 41 min | Off |

Bambu Studio, A1 mini, textured PEI, 0.4 mm nozzle, 0.2 mm layers. Keep the shell roof down and the surround front rim down. Print the one-piece camera base with both the PCB lands and rear edge flat on the bed. Four Arachne walls, 25% infill, no brim or supports in the trial. The 0.05 mm raster screens found no disconnected islands without prior support across 192 holder layers and 182 surround layers. Inspect the M3 hole ceilings, arch tips, thin fins and the four clip seats in the slicer. Print both wheel brackets with the inboard face down and stops up. Each had one connected first layer and no unsupported islands in 70 layers at 0.05 mm raster resolution. Check the peaked bore ceilings and both foot roots. Print the UPS adapter **flat underside down**, guard walls up. Nominal planar bed contact is 2,120 mm². The support-free trial used four Classic walls, 25% infill and no brim. Inspect the upright, countersinks, guard tips and layer bonding. The adapter showed no disconnected regions in 120 layers at 0.083 mm raster resolution. The chassis requires supports; independent support layers prevent the same simple raster comparison. Inspect the pilot ceiling and the inside of the tower. This does not assess overhang quality, sag or adhesion.

## Holds and evidence

**Check the harness with the actual 15 mm tier.** The former 16 mm first-bend envelopes crossed the opposite HAT. `tools/cad_tier.py` models shorter side exits for P3/P4 and H2, a compact lower USB body and an outboard turn for the lower power lead. These are design clearances, not qualified plugs. Do not trap the wires between boards or force a bend.

**Do not energise this assembly.** The [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) study includes allowances for the lower kit panels. [Waveshare Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) calls for its acrylic insulating board before use. Confirm actual panel fit, coverage, safe screw reach and insulation before use. The [manufacturer STEP](https://files.waveshare.com/upload/3/38/UPS_Module_3Sstep.zip) lacks full underside and wiring detail. Do not join regulator outputs.

The [mechanical screen](cad/generated/mechanical-review.json) records nominal clearance and fastener checks. See the individual checks and 38 study tests, including fixed pad contact, lateral restraint, rear retention, spring spans and release gauges. The withdrawal screen samples 29 positions with the panel and board envelope and four kit screws, not a continuous sweep or a harness test. Model gaps include 0.70 mm under the lead, 0.79 mm from lead to bracket, 1.10 mm between carrier ear and reserved wheel sweep, 3.75 mm to the stationary bracket, 14.09 mm from connector to PCB and 0.50 mm to the rear shell. Check actual plugs, wire routing and tolerances. These are geometry checks, not validation of flex, torque, shock, fatigue, cooling, insulation, stability or operation.

The [13-rule print report](Print-findings.md) records zero failures and 32 warnings. The shell has 17 including first-layer bevels and a 0.87 mm local section. The chassis has 10 including hole ceilings, a 35 mm bridge and a 0.62 mm section. The chassis also has a small-face warning. The adapter has four bed-bevel warnings at the underside M2.5 countersinks. Check for first-layer spread and confirm the heads seat flush. Both wheel brackets and the surround have no findings. The holder has one `min_wall` warning at bed XYZ (39.48, 91.53, 19.25). The reported 0.33 mm matches the side socket depth. At this station the STEP section behind that recess spans |X|42.45 to |X|44.72 in robot coordinates, leaving 2.27 mm of solid backing. Inspect both sockets and the small ramps on the actual print. Nothing has been physically printed or qualified.

## Reproduction

From `hardware/` in the engineering checkout, with the original UPS STEP outside the repo:

```sh
D=design/explorations/ups-cowl
.venv-cad/bin/python -B "$D/tools/release_step.py" --parts chassis camera_base camera_house body_shell ups_adapter wheel_mount_left wheel_mount_right
.venv-cad/bin/python -B "$D/tools/check_step.py"
.venv-cad/bin/python -B "$D/tools/validate_ups.py" /path/to/UPS_Module_3S.step
.venv-cad/bin/python -B "$D/tools/validate_orbbec.py" /path/to/Orbbec-V2.zip
.venv-cad/bin/python -B "$D/test_study.py" -v
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-Square-Braces.step
# Optional, private only:
.venv-cad/bin/python -B "$D/assembly.py" /tmp/TidyBot-V2-Square-Braces.step --gemini /path/to/Orbbec-V2.zip
.venv-cad/bin/python -B "$D/tools/sample_servo.py" /tmp/shoulder-fit
.venv-cad/bin/python -B "$D/tools/sample_ports.py" /tmp/ups-port-fit
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location rear
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location side
.venv-cad/bin/python -B "$D/tools/sample_pair.py" /tmp/clip-fit --location tower
PYTHONPATH=.tmp/viewlibs .venv-cad/bin/python -B "$D/review.py"
.venv-cad/bin/python -B tools/textcad.py guide generate
.venv-cad/bin/python -B tools/textcad.py guide verify
```

The assembly STEP is for review, not a plate. The seven `cad/step` files are separate prints; use matching revisions. Purchased models are simplified in the viewer and assembly. TidyBot hardware © Damien Tanner · CERN-OHL-P-2.0. SO-101 © TheRobotStudio (Apache-2.0). Three.js (MIT). No vendor endorsement.
