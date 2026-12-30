# Printing

**Unbuilt prototype.** Seven PETG parts, four official PLA+ links and seven PLA ElRobot parts. Target: Bambu A1 mini, 180 mm bed, project limit 170 × 170 × 175 mm. Read the [print-check findings](docs/PRINT_CHECK_FINDINGS.md) before slicing.

## Custom parts

Use the seven matching STEP files individually at 100% in the supplied bed orientations. The guide also offers derived STL previews. Use the [A1 mini profiles](cad/bambu/README.md) as starting points, not qualified settings. Inspect the slice before any print.

- **Chassis:** floor down. Use build-plate supports. Remove support inside all four hollow Pi posts and beneath the caster seat. Inspect the shoulders, pilots, wheel-brace roots, cable lanes and tower. Never force the shoulder servo into the pocket.
- **Gemini holder:** one piece, flat mounting faces down. Check the narrow rib, both horizontal pads, the countersink and the four recessed screw lands. Test the tower pilot in matching material first.
- **Wheel mounts:** print both hands, recessed inboard face down and raised stops up. Check all three hub screw seats and both locknut slots on each [wheel mount](docs/WHEEL_LINERS.md).
- **Shell:** roof down. Inspect the 87 mm unsupported bridge over the camera aperture, the 0.874 mm thin section, the roof-edge bevels and the shoulder cut. Review support options for the bridge before printing. Do not assume a clean roof or a safe snap fit.
- **Rear cover:** `body_front_panel` is the battery access part. Exterior down. Inspect the top hook, side keys and both underside tabs.
- **Slim wrist holder:** rear of camera rails down, PCB pilots vertical. Use [Slim Wrist PETG](cad/bambu/process/tidybot_wrist_petg.json) with an 8 mm outer brim and build-plate tree supports. [Wrist screw clearance](docs/WRIST_CAMERA.md) remains on hold; bench only.

The [chassis review](design/review/Review.md) gives dimensions and test-slice observations. Use the actual printed parts and inert gauges for fit checks; do not substitute samples from a different chassis.

## Official SO-101 parts

Print the unmodified official STL files in `cad/print/so101/`, from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) at commit `a758567` (Apache-2.0).

Follow the [official printing instructions](https://github.com/TheRobotStudio/SO-ARM100#printing-the-parts): PLA+, 0.4 mm nozzle, 0.2 mm layers, 15% infill, supports where overhangs exceed 45°, no supports in horizontal screw holes. Keep the official orientation and scale. Arrange parts individually. The checker cannot read these four STLs. The files under `cad/step/so101/` are assembly references only.

## ElRobot parallel gripper

Use one each of the seven matching `cad/step/elrobot/` files or their derived print STLs. **Keep the supplied orientations. Do not auto-orient, place on the horn or stand the jaws on their tips.** Do not mix this gear or these racks with upstream parts.

- **Base and jaws:** choose [ElRobot Diagonal PLA](cad/bambu/process/tidybot_elrobot_diagonal_pla.json). The base rests on an 80 × 2.8 mm diagonal rail land; each jaw rests on three heel flats with the finger and rack rising in a V. Use the 8 mm outer brim. Check that all flats and the brim adhere and stop if a part rocks or lifts.
- **Gear, shields and bracket:** choose [ElRobot PLA](cad/bambu/process/tidybot_elrobot_pla.json). Inspect the gear counterbores, thin walls, bracket grip and shield holes.
- **Both profiles:** 0.4 mm nozzle, 0.20 mm layers, four walls, 20% gyroid, automatic tree supports at 40° from horizontal. Leave supports enabled. The long sloped faces are 43° or steeper from horizontal; a 45° support threshold can put supports over entire faces. Do not treat this setting as a change to the independent print checks.

The seven single-part slices total approximately **82.5 g including 6.3 g of support** (Bambu Studio 02.09.01.70, A1 mini, textured PEI, PLA, supplied presets). Brims count toward total plastic, not support. These are slicer estimates, not measured yields. Bambu logged floating-fill clipping messages on the base despite completing the slice. Inspect its layer preview before printing.

The base and jaws still fail unsupported print checks. Review the first layers, roll stop, idler face, rack bridges and teeth. Clear all brim and support residue from slides. If the guides are damaged or bind, stop. See [assembly](docs/ASSEMBLY.md#arm).

## Print inventory

| Part | Qty | Material | Colour | File |
|---|---:|---|---|---|
| `body_shell` | 1 | PETG | chalk | `cad/step/body_shell.step` |
| `body_front_panel` | 1 | PETG | chalk | `cad/step/body_front_panel.step` |
| `chassis` | 1 | PETG | chalk | `cad/step/chassis.step` |
| `gemini_holder` | 1 | PETG | graphite | `cad/step/gemini_holder.step` |
| `wheel_mount_left` | 1 | PETG | graphite | `cad/step/wheel_mount_left.step` |
| `wheel_mount_right` | 1 | PETG | graphite | `cad/step/wheel_mount_right.step` |
| `Motor_holder_SO101_Wrist` | 1 | PLA+ | chalk | `cad/print/so101/Motor_holder_SO101_Wrist.stl` |
| `Upper_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Upper_arm_SO101.stl` |
| `Under_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Under_arm_SO101.stl` |
| `Wrist_Roll_Pitch_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Wrist_Roll_Pitch_SO101.stl` |
| `ElRobot_Base` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Base.step` |
| `ElRobot_Bracket` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Bracket.step` |
| `ElRobot_Gear` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Gear.step` |
| `ElRobot_Jaw_A` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Jaw_A.step` |
| `ElRobot_Jaw_B` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Jaw_B.step` |
| `ElRobot_Shield_A` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Shield_A.step` |
| `ElRobot_Shield_B` | 1 | PLA | chalk | `cad/step/elrobot/ElRobot_Shield_B.step` |
| `wrist_camera_mount` | 1 | PETG | graphite | `cad/step/wrist_camera_mount.step` |
