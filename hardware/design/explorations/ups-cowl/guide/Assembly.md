# Sloped-shell assembly · unpowered review

Use the matched study chassis, camera base, surround, shell and UPS carrier. The diagrams use inert envelopes. Do not install live cells, energise the robot or rely on animated insertion paths.

## Dry fit

Check the actual boards, connectors, camera and screws. Leave both GPIO headers unmated; the Pi uses a separate USB link for each driver. Confirm the chassis sits flat. Start with the wheel mounts and stack loose. Check all recessed seats, the angled shoulder pocket and the four stack holes. Check the fifth fixing beside the tower with the boards out. Test plastic threads on a printed sample; never pull a misaligned part home with screws.

## Bench carrier

- **Base panels:** Keep the solid insulating plate and both open frames supplied with the UPS. From the bottom up: printed carrier, solid acrylic plate, both frames, PCB. No printed stands. Match the 86 × 46 mm hole pattern and the cutouts around the components. Do not modify the acrylic or PCB.
- **Bench screws:** Use the four included M2.5 countersunk screws from the underside of the loose carrier. The model assumes a Ø5 mm head with a 90° cone. Measure overall length, including the head. The carrier uses about 2.9 mm of reach; confirm sufficient thread engagement without bottoming out. Stop if a screw is too short or the acrylic bows.
- **Clearances:** The panels are shown as three 2 mm layers, not measured kit dimensions. Check insulation, solder clearance and column engagement. Leave the battery bays empty and the top cover off. The UPS base, panels and four screws stay on the adapter for installation and service.

## Ports and leads

The Pi and both HATs turn together by 180° in plan. The Pi USB-C and micro-HDMI edge faces the inside of the robot, towards the rear. Keep the servo HAT upright and the DDSM HAT inverted. Both drivers connect via USB only. Leave both GPIO headers unmated. Set the stacking coupler aside. Mark the wheel connectors and label both ends of **three kenable MCA-013638 cables** (USB-A to USB-C, 20 cm, 5 Gbps) before closing the stack:

- **Arm:** Pi USB-A → lower Bus Servo HAT Type_C1, SW1 at USB.
- **Wheels:** Pi USB-A → upper DDSM HAT Type_C2 (ESP32-USB), switch at ESP32.
- **Gemini:** Reserve a Pi USB 3 port and the third cable for the camera adapter in G-12.

Keep the HAT kit cables as spares. The wrist camera has its own supplied lead. Check boot shapes, slack and isolation. Do not join regulator outputs or connect a supply.

## Pi and chassis

- **Bottom screws:** Viewed from the front, the complete stack is 4 mm farther left. Use the four mounting holes at X−9 and +49, USB-C towards the tower, USB-A and Ethernet towards −X. Leave the caster off. Fit the four lower M2.5 × 6 screws from below into the female–female posts. Confirm the board bears evenly. Dry-fit the cooler and check header clearance.
- **Access check:** The front screw at X−9 shares the edge of the caster opening. Check that its head seats completely and remains clear of the flange. Fit the caster only after this check.
- **Pi USB-C:** UPS 5 V output → Pi USB-C power input. This is not a driver data cable. The power socket faces inwards (+Y), beside the tower. Use a slim or straight plug. The orange elbow is illustrative only. Check the actual plug, lead bend and strain relief. No electrical connection is approved.

## Front caster

- **Support:** Fit only the large #2692 under the nose. The offset is intentional. Check flange seating, free ball rotation and all three blind pilots.
- **Metal seats:** Trial-fit the three metal seats and three 3 × 8 K30 countersunk thread-formers from below. Confirm the heads and tips clear the ball and Pi hardware. Stop if the seats rock or the plastic turns white. Recheck tipping stability before any powered work.

## Wheel mounts

- **Check the keys:** With a pilot pointing up and the lead pointing down, rest both raised ribs on the fixed hub flats. All three holes should line up without force.
- **Socket access:** The two open feet are 42 mm apart on each side. Before fitting the UPS, check that a 5.5 mm socket reaches both M3 locknuts from above. The tool allowance is 11 mm outside diameter. Use the matching chassis; there are no captive nut slots.
- **Seat each hub:** Test the KA2.5 × 12 countersunk self-tapping screws in the empty mount. Measure 5 mm projection including the point. Use a slim shaft, at most 4 mm for the final 8 mm. Start all three per side by hand and tighten evenly without pulling a misaligned hub into place.
- **Route the lead:** Feed the lead from below and guide it rearward over the low square brace. Keep it out from under the wheel foot. The study leaves 3 mm straight after the fanout, then uses an R14 bend directed 55° rearwards from vertical. Do not force the bend. Check clearance above the brace and away from the tyre as you slide the wheel in.
- **Bolt to the floor:** Slide each assembly in from outboard. Check the wall ends meet the stationary mounts. Insert two M3 × 12 button heads per side from below. Fit DIN 985 nuts metal face down, nylon up. Hold each nut with a 5.5 mm socket and turn the 2 mm hex key below. The 3 mm floor, 5 mm foot and 4 mm nut put the tip flush without washers. Check that full threads engage the nylon, not just the tip chamfer. Stop if engagement is incomplete or a foot distorts.
- **Stiffening walls:** Both ends of each wheel bracket meet perpendicular walls. The rear brace is 3 mm thick and 5 mm high so the wheel lead passes above it. Check that it touches the bracket with no wire trapped. The forward wall joins the tower across 32 mm; the full rear wall still links the guard posts. Check the junctions for cracks and the chassis for bowing.
- **Check before power:** Turn both wheels by hand with and without the shell. Check clearance to the UPS and verify the front caster sits on the ground. Keep power disconnected.

## Stack and tower

- **Shoulder:** Try the unpowered STS3215 in the fit sample first. The 31.6 × 24.6 mm pocket has nominal interference of 0.10 mm per wall. Align the case rib and cover with their reliefs. Lower along the tilted pocket axis, keeping the lead in the tower notch. Do not force the case or pull it in with screws. Check seating and all four M2 lands before attaching the arm.
- **Board stack:** Keep the four 20 mm female–female posts between Pi and servo HAT. Use four 15 mm M2.5 male–female posts between the servo HAT and inverted DDSM HAT. Both drivers use USB. Keep both GPIO headers unmated; do not fit the stacking coupler. Dry-fit with the actual leads: the model leaves only 0.30 mm between J1 and TVS1. Check pin lengths, solder clearance and isolation.
- **Holder:** The 4 mm wide seats keep the camera centred above the offset stack. Place the four 0.2 mm insulating shims. Start the one-piece finned `camera_base` 4 mm towards the nose to clear the servo. At 8 mm above the seats, slide back 4 mm and lower onto the four posts. Start the four M2.5 × 6 upper screws. Check that the full-height back and narrow ribs clear the PCB and solder tails at J4, H1 and DC1. Stop if the base rocks.
- **Tower anchor:** With the camera and shell off, pass a slim driver through the −X peaked opening below the vents. Drive one 3 × 8 mm K30 horizontally from the front at X−16.25, Z84.5. The Ø2.5 × 6.4 mm pilot gives 4.5 mm nominal entry. Keep the head flush. Do not pull a bent PCB into place.

## Gemini and USB

- **Camera:** Use the Gemini 335 V2.0 housing without rubber feet. With the shell and surround off, lower it vertically onto both curved saddles. The wider back cannot pass through the smaller front opening. Seat both rear flats against the uprights. Fit two slim M3 × 6 buttons from behind on 45 mm centres. Check projection through the print first: 2.8 mm nominal, **3 mm maximum**. Do not tighten to close a gap or tilt the camera.
- **USB drop:** Fit one 90° USB-C adapter from the **Cable Matters 201313** kit (40 Gbps) in the Gemini’s recessed side socket. Choose the orientation that directs the plug down the open −X side. Connect the third **kenable MCA-013638** (20 cm, 5 Gbps) between the adapter and a Pi USB 3 port. The 8.5 mm projection is a drawing allowance, not a measurement of the adapter. Check full seating, support the cable and keep the clip guides clear.
- **Other leads:** The former 16 mm cable drops do not fit the 15 mm tier. Check compact side exits at P3/P4 and H2, the servo USB boot and outboard power lead away from DC1. The model is not a complete loom. Stop for pinching or inadequate bend radius; keep slack clear of the tower, UPS and wheels. No live connection.

## Carrier installation

- **Engage:** With power isolated and the shell off, lower the adapter with the UPS base already bolted on. Keep the cells and cover out. Start 4 mm back, lower level to the rear posts and slide forward until the upright sits flat against the tower. Support the adapter until secured.
- **UPS anchor:** Drive a single countersunk 3 × 8 mm K30 horizontally from the rear across the empty bays. The axis is 18 mm above the adapter underside. The Ø2.5 × 6.4 mm tower pilot gives 5.2 mm nominal entry. Check the real driver clears all ribs and contacts. Stop if it binds or the head stands proud. Do not pull a misaligned tray into place.
- **Rear posts:** The UPS is hidden here for visibility. Fasten the two rear ears from above using one K30 3 × 8 per guard. The Ø6.6 mm posts have Ø2.5 × 6.4 mm trial pilots. Check the real head, driver, wall thickness and clearance to the wheel. Avoid repeated tightening into PETG.
- **Wire guards:** Keep the loom inside both curved side walls on the UPS carrier. Use separate strain relief. Confirm the cable cannot escape around the ends, touch a tyre or cross either screw head. Turn both wheels by hand and check slack at full steering and arm travel with all power disconnected.
- **Cells and cover:** Only after all three screws are seated, check the fit of the inert cell gauges and top cover. They conceal the horizontal screw. Leave live cells out.
- **Removal:** Isolate and disconnect. Remove the cover and inert cells first. Support the tray, remove the two rear screws and the horizontal tower screw, slide back 4 mm and lift clear. Keep the UPS base and acrylic attached to the adapter.

## Shell and rear controls

- **Vertical drop:** Leave the upper arm, both rear controls and camera surround off. The shell opening has no cable cutout. Check the lead stays in the tower notch as you lower the shell straight over the Gemini and shoulder. Stop if the lead catches. Align all four hooks with their floor openings before pressing above the catches. Do not load the camera or USB plug.
- **Rear clips:** Check that both pads sit on the fixed rim without rocking and the rear hooks catch under the 19.05 mm floor springs. For release, push each spring towards the back wall through the inboard opening from below. Never pry on the rear controls or use the UPS as a stop.
- **Side clips:** Check both 15 mm floor springs near the front. Confirm that the hooks engage and both springs return fully. For release, press these springs towards the centre, not towards the back. Hold all four catches clear for the first 5 mm of straight lift. Stop if a spring binds or whitens.
- **Panel holes:** Dry-fit the controls in the loose shell. Looking at the rear, the Ø7.55 mm barrel jack is 9 mm left of centre and the Ø11.8 mm push-button is 9 mm right of centre. Both are 22 mm above the hem. Check the retainers on the 2.4 mm wall and remove both parts for shell installation.
- **Rear controls:** These are position gauges, not a verified installation sequence. Neither control can pass vertically through the UPS. Confirm access for the actual nuts and prewired plugs with the shell seated. If access is blocked, stop rather than trapping a lead. Disconnect and withdraw both fittings before shell removal.

## Front surround

- **Clip guides:** Use the matching holder and surround. Check the two 2.25 mm bottom fingers against their shaped saddle pockets and the two small inside catches against the backplate edges. Dry-fit the empty pair first. All four should seat without rocking. Stop for binding, whitening or cracks.
- **Fit last:** With the camera secured, USB connected and shell seated, slide the wide end of the surround over the camera from the front. Keep it level and press evenly on the rim, never the glass. Check the front stops, both lower fingers and both rear catches. The rear faces should be flush with a 0.40 mm perimeter seam. Pull evenly forward for service. The trim does not support the camera.

## Arm

Support the arm with power disconnected. Follow the SO-101 follower instructions from joint 2 through the wrist roll horn only. Omit the pan base, fixed follower and hinged jaw.

Follow [NormaCore’s illustrated assembly](https://github.com/norma-core/norma-core/blob/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/hardware/pgripper/Gripper_ElRobot.pdf), steps 1–9 and 12. Use four M3 × 8 to secure the base, its stop opposite the pitch tab at zero roll. Seat the idler, plug in ID 5 and fit the servo and wire bracket with four M2 × 6 self-tappers. Fit the drive horn with one M3 × 8. Centre the two racks equally on the matched pinion before fastening it with four M3 × 8. Use one M2 × 6 per shield. Leave the camera off.

Do not copy a displayed pose or stock calibration. Check clearances, cable slack and balance by hand. Stop if the teeth bind or skip. The 54 mm aperture and −100° to +130° roll are simulation targets only.

## Review

- **Shell off:** Review the Pi supports, tower anchor, rear and side spring windows, camera clamp, cable drop and UPS clearances. The stack and camera remain on the chassis. Check the mount without its cosmetic surround.
- **Battery side:** Before covering the UPS anchor, check the three carrier screws, cable bends and withdrawal clearance. No live cells. Resolve the insulating board requirement before power.
- **Backplate:** Confirm the finned face sits flush with the surround, both slim button heads are recessed and the vertical slots are clear. Cooling, motion, torque and physical fit remain unverified.
