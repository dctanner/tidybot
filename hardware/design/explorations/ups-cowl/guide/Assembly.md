# Sloped-shell assembly · unpowered review

Use the matched study chassis, camera base, surround, shell and UPS carrier. The diagrams use inert envelopes. Do not install live cells, energise the robot or rely on animated insertion paths.

## Dry fit

Check the actual boards, connectors, camera and screws. Confirm the chassis sits flat. Start with the wheel mounts and stack loose. Check all recessed seats, the angled shoulder pocket and the four stack holes. Check the fifth fixing beside the tower with the boards out. Test plastic threads on a printed sample; never pull a misaligned part home with screws.

## Bench carrier

- **Pads:** With power isolated, place a dummy board on the four 6.5 mm pads of `ups_adapter`. Check the 86 × 46 mm pattern, underside solder clearance, terminal access and insulation space. Do not install cells.
- **Bench screws:** Trial-fit the four M3 × 14 button heads from underneath the loose adapter. Check the actual threads, pillar depth and underside clearance before ordering or tightening. Keep the four screws with the module for service.
- **Clearances:** The cell envelopes and top guard show space claims only. The upper cover does not replace the required lower acrylic insulating board. Stop at an unpowered mock-up.

## Ports and leads

Identify the Pi, lower servo HAT and inverted upper DDSM HAT. Mark the two board USB leads and the wheel connectors before closing the stack. Check actual boot shapes, cable slack and isolation. Do not join regulator outputs or connect a supply. Servo identification and commissioning require a separate qualified procedure.

## Pi and chassis

- **Bottom screws:** With the caster off, rest the Pi on the four hollow supports. Fit the four lower M2.5 × 6 screws from below into the female–female posts. Confirm the board bears evenly. Dry-fit the cooler and check header clearance.
- **Access check:** The forward screw recess shares the caster opening. Check that its head seats completely and remains clear of the flange. Fit the caster only after this check.

## Front caster

- **Support:** Fit only the large #2692 under the nose. The offset is intentional. Check flange seating, free ball rotation and all three blind pilots.
- **Metal seats:** Trial-fit the three metal seats and three 3 × 8 K30 countersunk thread-formers from below. Confirm the heads and tips clear the ball and Pi hardware. Stop if the seats rock or the plastic turns white. Recheck tipping stability before any powered work.

## Wheel mounts

- **Check the keys:** With a pilot pointing up and the lead pointing down, rest both raised ribs on the fixed hub flats. All three holes should line up without force.
- **Load the locknuts:** Insert two DIN 985 M3 nuts per side from inboard, metal face down, nylon up. Keep the flats parallel to the slots.
- **Seat each hub:** Test the KA2.5 × 12 countersunk self-tapping screws in the empty mount. Measure 5 mm projection including the point. Use a slim shaft, at most 4 mm for the final 8 mm. Start all three per side by hand and tighten evenly without pulling a misaligned hub into place.
- **Route the lead:** Feed the lead from below. Keep it clear of the driver, floor, wheels and moving parts. Check the bend without forcing the jacket or lifting a foot.
- **Bolt to the floor:** Slide each assembly in from outboard. Check the stationary brace seats, then fit two M3 × 12 screws upward per side. Confirm the threads reach through the nylon. Stop for distortion or loose nuts.
- **Check before power:** Turn both wheels by hand with and without the shell. Check clearance to the UPS and verify the front caster sits on the ground. Keep power disconnected.

## Stack and tower

- **Shoulder:** Dry-fit the unpowered shoulder servo in the pitched tower. Check the seating faces, cable exit and side screw access. Support the assembly; keep the moving arm off.
- **Board stack:** Check the lower HAT and stacking header on the first 20 mm tier. Fit the male–female posts through the lower HAT and place the inverted DDSM HAT on the second tier. Keep its GPIO header unused. Check actual pin lengths and insulation.
- **Holder:** Place the four 0.2 mm insulating shims. Start the one-piece finned `camera_base` 4 mm towards the nose to clear the servo. At 8 mm above the seats, slide back 4 mm and lower onto the four posts. Start the four M2.5 × 6 upper screws. Confirm the rails clear the solder tails and H1 connector.
- **Tower anchor:** Before installing the camera or shell, check the rounded tab bears flat on the tower boss. Drive one 3 × 8 mm K30 countersunk plastic thread-former vertically down into the Ø2.5 × 6.4 mm pilot. Nominal entry is 4.5 mm. Keep the head flush. Do not substitute an M3 machine screw. Stop for gaps, cracks, a spinning pilot or a bowed PCB.

## Gemini and USB

- **Camera:** Rest the level Gemini on both pads. From the finned rear face, fit two slim M3 × 6 buttons on 45 mm centres. Verify actual projection before tightening: 2.8 mm nominal, **3 mm maximum**. Check both heads sit below the rear face.
- **USB drop:** Connect a compact right-angle USB-C plug in the recessed side socket. Route the jacket down through the rail relief. The design gauge projects 8.5 mm from the socket; no specific cable is qualified. Check strain relief and keep the clip guides clear.
- **Other leads:** Trace the Pi and HAT connector ends, left and right motor ports and arm lead. The display does not show a complete loom. Keep slack away from the tower screw, UPS slide path and wheel sweep. No live connection.

## Carrier installation

- **Engage:** With the shell off and leads disconnected, lower the mock-up 9 mm behind its final position. Slide forward to seat both tabs in the tower. Check the two rear ears rest on the posts without force.
- **Service screws:** Fit two K30 3 × 8 countersunk screws vertically from above, one at each rear post. Confirm 5 mm nominal entry and free driver access beside the board. Check the guard, cell and insulation allowances.
- **Removal:** Disconnect first. Remove both service screws. Slide the carrier back 9 mm before lifting. The wheels and the four bench screws stay in place.

## Shell and rocker

- **Vertical drop:** Leave the upper arm, rocker and clip-on surround off. Support the robot and lower the one-piece shell vertically around the fixed Gemini and shoulder. Check the two snap cams and the wire path. Stop if the camera or USB lead takes any load.
- **Rocker:** Insert the low rear rocker only after the shell is seated. Check the terminal clearance with no power. Remove the rocker before lifting the shell.

## Front surround

- **Clip guides:** The two slim fingers under `camera_house` mate with the saddle pockets. Test layer strength, flex and release on a sample. The trim does not hold the camera.
- **Fit last:** With the camera secured and USB already connected, slide the open end of the surround straight back from the front. Keep it level. Check the 0.40 mm backplate seam, open fins and full seating of both hidden clips. Do not press on the glass. Pull evenly forward for service.

## Arm

Support the robot and arm. Follow the official SO-101 follower instructions from joint 2 outward. Omit the pan base. Do not infer horn alignment from the displayed pose. Check cable slack, gripper clearance, balance and travel by hand. The wrist camera fitting remains on hold.

## Review

- **Shell off:** Review the Pi supports, tower anchor, released side snaps, camera clamp, cable drop and UPS clearances. The stack and camera remain on the chassis. Check the mount without its cosmetic surround.
- **Battery side:** Check the two UPS screws, tongue engagement and withdrawal clearance. No live cells. Resolve the insulating board requirement before power.
- **Backplate:** Confirm the finned face sits flush with the surround, both slim button heads are recessed and the vertical slots are clear. Cooling, motion, torque and physical fit remain unverified.
