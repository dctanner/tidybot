# TidyBot — mechanical design

**Prototype CAD, revision `tidybot-v1-ddsm210`.** No physical fit, load or power qualification. See [status](docs/STATUS.md), [assembly order](docs/ASSEMBLY.md) and the [chassis review](design/review/Review.md).

Dimensions are millimetres in the robot frame. Forward is −Y toward the camera, +Y toward the battery cover and +Z up. Nominal ground is Z−2. Use the coordinates rather than inferring handedness from part names. Geometry is in `tools/cad_*.py`, dimensions in `tools/params.py`, placements in `tools/datums.py`. See [CAD workflow](docs/CAD_WORKFLOW.md) and [print inventory](PRINTING.md).

## Body shell: sized to a 180 mm print bed

`body_shell.step` is a single chalk PETG part, 168 × 168 × 104.63 on the bed, printed roof-down. Its vertical faces are at Y±84. The 2.4 mm roof is level at Z122.5, or 124.5 above nominal ground. The bottom edge is level at Z17.873, covering the chassis floor while exposing the bottom of each tyre.

- **Roof height:** the shoulder tower rim is at Z121.95. The roof skin surrounds it, leaving the rim recessed 0.55. There is no pedestal. The lid does not carry the arm.
- **Edges:** R22 plan corners and a 1.5 mm high bevel blending into R4.5 at the roof. The roll starts above the round rocker bezel. The shell has no ventilation slots; check temperatures under load.
- **Camera aperture:** 99 × 32, centred at X0, Z99.7 on the −Y wall. The camera stays on the chassis when the shell is removed. Inspect the long bridge, first-layer edges and thin sections in the [print findings](docs/PRINT_CHECK_FINDINGS.md).
- **Fitting:** lower the shell vertically over the tower before fitting the upper arm. Dress cables independently. Check both side tongues, free tyre rotation and camera clearance. Do not force a misaligned latch.

### Rear battery cover and controls

`body_front_panel.step` is the removable **+Y battery cover**, printed exterior down. Engage the upper tongue with the bottom tilted outward about 25°. Guide the four arc keys into place and check both underside tabs return. Turn off and disconnect before service. Hold both tabs down through the first 3° of removal, then tilt and unhook. The round rocker is at X49, Z106 above the cover. See [cover joint](docs/FRONT_PANEL.md) and [rear controls](docs/REAR_CONTROLS.md).

## Chassis with integral shoulder tower

`chassis.step` prints floor-down, 162.2 × 162.2 × 101.95. The 3 mm floor spans Z20–23. Two curved walls on each side connect the shoulder tower to the stationary wheel mount. The flared roots blend into the floor; the cable runs between the walls. Check both bearing lands touch without preload. Clear slicer support from the caster recess and all four hollow Pi posts.

## Drive

Two [DDSM210 hub motors](docs/WHEEL_LINERS.md) run on a 135 mm track. Tyre diameter is 74.5; axle Y34, Z35.25. Each mount uses three pointed KA2.5 × 12 screws at the motor and two M3 × 12 through-bolts with captive DIN 985 locknuts at the floor. The two wheel IDs are 1 and 2 on the separate DDSM controller, not the arm bus.

The #2692 ground caster at Y−62 covers one Pi screw, so fit the Pi first. Its three 3 × 8 countersunk plastic thread-formers and proposed metal seats require a physical fit check. The #955 rear anti-tip at Y48 rides 1.1 above the ground. Check actual support reactions, retention and tipping margin.

## Arm: SO-101 mounted at its first real joint, flush with the roof

The four SO-101 links through wrist pitch from TheRobotStudio SO-ARM100 (`a758567`) are unscaled and unmodified. The base, `shoulder_pan`, mounting plate, `Rotation_Pitch_SO101` and `Motor_holder_SO101_Base` are omitted. The wheels provide heading. Five 12 V 1:345 servos drive shoulder lift, elbow, wrist flex, wrist roll and gripper (IDs 1–5).

- **Load path:** a vaulted seat and braced hollow stem carry the lift servo to the floor. The [41.7 × 31.4 surround](docs/SHOULDER_INSERT.md) and the arm datum are independent of shell height. The lift axis runs along X at Y4, Z139.2.
- **Roof opening:** 42.6 × 32.3 around the case, 0.45 nominal clearance per side and a 4.9 local relief at the +X lead exit. Check the 6.2 mm tower notch, both cables, bend radii and slack through travel.
- **Fit hold:** pocket floor Z103.9, depth 18.05. The nominal 0.1 interference per wall requires measurement. Do not force the servo. Four supplied M2 screws bear on 2.2 mm clamp lands with Ø4.6 teardrop access bores.
- **Hand:** [NormaCore ElRobot](docs/ASSEMBLY.md#arm), driven by ID 5. Each opposed rack travels 27 mm nominally. The pinion uses the original hub, with an 11.25 mm root radius to clear the 11.50 mm rack tips, a 13.45 mm outer radius and matching terminal flank relief. The base prints on an 80 mm rail flat and each jaw on three heel flats. These diagonal cuts replace edge contact on the bed without moving the bolt pattern, rack teeth or fingertips. The wrist-to-tip distance is 164.55 mm from flex, including 61.1 mm to the horn. Roll is indexed with the stops opposed. Neither motion nor grip force has been qualified.
- **Travel:** `LIFT_RANGE = (−0.50, 0.80)` rad, approximately −29° to +46°. Enforce in software and servo limits. Seven sampled positions give minimum upper-arm clearance of 4.70 to the shell and 5.25 to the chassis. This is not a continuous motion check. Confirm load, cable and wrist clearance over the whole working range. Support the arm when torque is disabled.

## Electronics and cameras

The [Pi and driver stack](docs/DDSM_STACK.md) sits on integral posts, with two 20 mm brass standoff tiers. The servo HAT faces up and the DDSM HAT faces down. Both use separate USB connections, with neither GPIO header mated. The UPS supplies 5 V to the Pi USB-C power input. The holder rests on four 0.2 insulating shims and a tower tie. Do not bend a PCB to seat the holder.

**Main camera: Orbbec Gemini 335**, 90 × 25 × 30 mm, 97 g ([datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf)).

- **Pose:** 0° pitch; housing face centre (0, −79.5, 99.7). The glass is 4.5 behind the outer wall plane. The top at Z112.2 is 7.9 below the flat inner roof. Calibrate the real optics and verify close-floor coverage; see [sensing](SENSING.md).
- **Height constraint:** the PCB top is at Z80.976. P2 reaches Z86.176. The housing bottom at Z87.2 leaves a nominal 1.024 to the header through insertion and when seated. Verify actual pins and solder tails before fitting.
- **Mount:** `gemini_holder.step` has two 19 mm feet and level 12 × 8 pads on 45 mm centres. The pads stop behind P2. The two M3 × 6 buttons enter horizontally from behind through 3 mm lands. Measure tip projection through each seat before assembly: 3 mm maximum. See the [holder procedure](docs/GEMINI_MOUNT.md).
- **USB:** use one inward-facing Cable Matters 201313 adapter at the Gemini and a 20 cm kenable MCA-013638 cable to the Pi. The outward full-size elbow hits the shell. Check the [three USB cable routes](docs/ELECTRONICS.md) before closing.

**Wrist:** The Waveshare IMX335 5MP USB Camera (B) sits on a 26 mm TidyBot frame. A 10 mm folded PETG spine connects it to the NormaCore idler foot. Installation is on hold because of [servo clearance](docs/WRIST_CAMERA.md). The guide shows this print separately.

## Battery, mass and stability

The removable 3S pack stands on the chassis between the rear tyre arcs. Nominal gauge: 100 × 21 × 46 at Y55–76. Lift the XT60 above the pack, disconnect by the housings, clear the insulated balance connector and withdraw the pack by its ribbon. No onboard charging or automatic low-voltage cutoff. See [power limits](POWER.md).

Nothing has been weighed. The axle is 30 mm behind the shoulder; the raised anti-tip is not a normal support. Check loaded reach, braking, acceleration, slopes and tipping stability before operation.
