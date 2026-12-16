# Gemini 335 · integral tower mount

Two independent rounded ears grow from the tower sides. Each is 3 mm thick at its screw. A separate 20 mm wide lip on the tower centre projects up to 4 mm under the camera. Its front edge is 1.6 mm thick. **Keep holding the camera until both screws are secure.** The lip is not a stand.

The two coplanar seats set the 10.3° downward aim. The camera face stays at Z64, nominally 0.8 mm behind the panel. The front panel carries no camera load.

## Fastener limits

- Use two M3 × 0.5 button heads, nominally 6 mm **under the head**, on 45 mm centres. Head Ø5.4–5.7 mm, height ≤1.8 mm. Check suitable spare horn screws first. No washers, nuts or inserts.
- Each Ø3.4 mm hole goes straight through **3.0 mm of plastic along the screw axis**. The screw head sits on the flat back of the wing and projects into the space beside the tower. Do not countersink or recess it.
- **3.0 mm is the maximum permitted entry, not a minimum.** A measured 6.0 mm screw through a 3.0 mm wing gives exactly 3.0 mm. A 6.2 mm screw gives 3.2 mm and must not be used. A thin printed wing can also give excess projection. Select slightly shorter screws within the nominal size when needed. Account for measurement uncertainty.

## Assembly

1. **Work on the unpowered bare chassis** before fitting the decks, wheels, arm, leads or shell. Inspect both holes, the two seating faces and the lip for strings, burrs and distortion. Confirm straight access with a long, slim 2 mm hex driver.
2. **Measure without the camera.** Seat each button flat against the rear of its wing. Measure projection past the inclined face along the screw axis. Aim for 2.8–3.0 mm with the upper measurement bound no greater than 3.0 mm. If unsure, stop. Remove both screws and keep each paired with its hole.
3. Bring the Gemini directly in from the front, glass forward, USB-C to the robot’s left. Hold its rear edge on the short centre lip against both ears. Both holes must line up without rocking, forcing or pulling the camera into position with a screw.
4. Keep supporting the camera. Start both screws straight from behind, following the hole axes rather than the horizontal floor. Alternate sides until the heads sit flat. **0.4 N·m is the camera limit**, not a qualified tightening torque for the print. Stop on any binding, deformation or misalignment.
5. Fit and strain-relieve the compact USB-C cable, keeping the path clear of the shell. Install the [front panel](FRONT_PANEL.md) last. To service the camera, disconnect all power and remove the panel, shell and obstructions to the driver path. Hold the camera, withdraw both screws and lift it off the lip. Never lift the robot by the camera.

## What has been checked

[Nominal STEP checks](../cad/generated/validation/gemini.json) cover lip contact, flat head seats, round shank holes, front approach, straight Ø5 × 100 mm driver and rear screw feed. Nominal minimum driver clearance is 1.26 mm. The 3 mm entry limit must still be checked physically on each wing. The checks cannot qualify actual seating, retention, vibration, driver handles or [camera calibration](CAMERA_CALIBRATION.md).

A compact 11 mm plug allocation is not a selected cable. The 20.3 mm boot still interferes with the shell or panel. Check the actual boot through the entire shell fitting path. See [open issues](STATUS.md).
