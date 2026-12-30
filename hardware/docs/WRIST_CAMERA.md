# Wrist camera

## Camera

The [Waveshare IMX335 5MP USB Camera (B), SKU 26719](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) uses a slim PETG bracket at the ElRobot idler. **Keep the camera off the robot.** The M3 screws do not meet the servo clearance requirement.

![Folded spine, TidyBot PCB seat and nominal camera position](../guide/wrist-mount.png)

The foot is the first 4.5 mm of NormaCore's [square_34mm holder](https://github.com/norma-core/norma-core/blob/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/hardware/pgripper/STEP/camera_mounts/CameraMount_square_34mm.stp), taken from its installed position in `Gripper.stp`. The 34 mm name does **not** specify the TidyBot camera hole spacing. The foot's V section narrows into a 10 mm wide folded spine and flares into the 26 mm TidyBot frame. The complete camera end beyond X = −40 mm in the idler frame, including its 7 mm rails, stays at the same position and angle.

The [outline drawing](https://www.waveshare.com/img/devkit/accBoard/IMX335-5MP-USB-Camera-B/IMX335-5MP-USB-Camera-B-details-size.jpg) shows a 25 × 24 × 1.6 mm PCB, four Ø2.2 holes on 21 × 13.5 mm centres, rows 1.5 and 15 mm from the non-connector edge. The lens is 8.25 mm from that edge. The board sits flush across a 23 × 9.5 mm through-slot and a 17 mm wide, up to 4 mm deep component recess. No PCB spacers.

## Printing the mount

Bench reference only. Use [wrist_camera_mount.step](../cad/step/wrist_camera_mount.step) in nonconductive PETG. Print **rear of both camera rails down, four PCB pilots vertical**. Do not auto-orient. Bed envelope: 26.00 × 46.46 × 52.05 mm. The Slim Wrist PETG profile uses 0.20 mm layers, four walls, 25% gyroid, an 8 mm outer brim and build-plate tree supports at 45°.

The centre of mass lies outside the bare footprint. Check brim adhesion, the bevel at the bed, support under the idler end and the 0.88 mm edge beside the bolt opening. Stop if the part lifts or rocks. Remove support without cutting the locating edge. Check the 14 mm bolt pitch and narrow lands. The flex and creep of this arm under cable load have not been measured.

## Fitting the camera

1. **Do not install on the arm.** Two M3 × 6 button heads would pass through 2.5 mm clearance lands and the base into the idler. At 6.0 and 6.2 mm under-head length the modeled free distances to the servo are 1.75 and 1.55 mm, below the required >4 mm. The manual’s M3 × 8 camera screws are not for this bracket. Shortening the screws alone would lose idler engagement. Resolve the retention method and measure actual clearances first.
2. With the board removed, drill only the four small PCB guides through to Ø1.6 mm and tap M2 × 0.4 through the 7 mm rails. Clear all chips. Do not drill the PCB or tap the two M3 clearance holes.
3. On the bench, place the board with USB at the free end. Check the lens fasteners, rear components, connector and solder joints through the openings. Do not pull a rocking board flat with screws. Start four M2 × 8 socket caps (head ≤ Ø3.8) from the lens side and tighten lightly in a diagonal pattern. Nominal rear margin is 0.6 mm.
4. Check insulation, cable slack, strain relief and near focus. The nominal 39° inward aim and 66.25 mm lateral offset refer to the PCB at the lens axis, not optical calibration. Recalibrate intrinsics and hand–eye geometry after fit approval. Verify visibility at multiple openings and through roll travel.
