# Wrist camera

Use the [Waveshare IMX335 5MP USB Camera (B), SKU 26719](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) with the custom PETG holder. The design follows the [Waveshare outline drawing](https://www.waveshare.com/img/devkit/accBoard/IMX335-5MP-USB-Camera-B/IMX335-5MP-USB-Camera-B-details-size.jpg). Physical fit and close focus are untested.

## Camera

![IMX335-B holder and exploded mounting diagram](../guide/wrist-mount.png)

The 25 × 24 × 1.6 mm PCB has four Ø2.2 mm holes on 21 × 13.5 mm centres. The two rows are 1.5 and 15 mm from the edge opposite the connector. The lens axis sits between them, 8.25 mm from that edge, **not at board centre**. The holder keeps the SO-101's 25° aim and leaves the connector edge open.

The PCB sits flush against the flat frame. A **23 × 9.5 mm through-slot** clears the rear lens screws. A second cut, **17 mm wide and up to 4 mm deep**, opens toward the USB end for the [rear components](https://www.waveshare.com/img/devkit/accBoard/IMX335-5MP-USB-Camera-B/IMX335-5MP-USB-Camera-B-details-13.jpg). One inside edge slopes for printing. The screw holes are in the continuous side rails, not raised bosses. No mounting pads, spacers or washers are needed.

## Printing the mount

Print one [wrist_camera_mount.step](../cad/step/wrist_camera_mount.step) as exported, flat side down. Use non-conductive PETG. The 55.40 × 39.97 × 26 mm part uses the structural profile: 0.4 mm nozzle, 0.2 mm layers, four walls, 25% gyroid, no supports. Inspect the 9.5 mm bridge across the slot, the sloped pocket wall, pilot holes and screw recess in the slicer.

With the PCB **off the mount**, check the pilot spacing against the board. Drill the four guides perpendicular to the mounting face to Ø1.6 mm through the 7 mm thick frame, then tap M2 × 0.4 through. Clear all chips and burrs. Do not drill the PCB.

## Fitting the camera

1. With power disconnected and the arm supported, check that two M3 nuts are seated in the SO-101 follower recesses. If missing, remove the gripper servo, load the nuts and refit the servo with its original screws. Attach the short ear with two M3 × 8 button heads in the shared recess. Check screw tips and free jaw travel.
2. Point the lens toward the fingers, with the USB connector at the **free end**, away from the bent web. Rest the board directly on the flat frame without screws first. Inspect through the slot and open end. Stop if any component, lens screw or solder joint touches the frame, or if the board rocks. Do not pull the PCB flat with the screws.
3. Start four M2 × 8 socket caps from the lens side and tighten lightly in a diagonal pattern. Each screw passes through 1.6 mm of PCB and engages 6.4 mm of PETG, ending nominally 0.6 mm short of the back. Check screw heads clear the lens housing and nearby circuitry.
4. Strain-relieve the supplied USB lead with slack for wrist roll. Check plug clearance, insulation and cable bends through the intended travel before powering. Confirm the image orientation and focus at actual pick distances before calibration.

## Checks still needed

The guide shows the holder separately. The CAD checks use nominal dimensions and an estimated connector envelope, not a measured camera or a flexing harness. The fixed-focus lens has a listed 175° field of view; measure the usable view, distortion, gripper occlusion and camera pose at the capture resolution. Check streaming and USB current with the Gemini running. See [calibration](CAMERA_CALIBRATION.md) and [power](../POWER.md).
