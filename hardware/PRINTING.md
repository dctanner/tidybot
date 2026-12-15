# Printing

**No physical prints yet.** Bambu Studio CLI generated toolpaths without supports for the chassis, caster mount, wheel mounts, battery deck, hinged hatch, front panel and shell using the project A1 mini PETG profiles (0.4 mm nozzle, 0.2 mm layers). Shell overhang findings remain open. Inspect the layers in graphical preview before printing. Treat the first prints as fit tests. Open issues are in [docs/STATUS.md](docs/STATUS.md).

Printer: Bambu A1 mini (180 mm bed). Every part fits a 170 × 170 × 175 mm envelope. There are 18 prints: 12 custom parts in PETG, and 6 official SO-101 parts in PLA+.

## Custom parts

Use the chassis, shell, front panel, both wheel mounts and caster mount as a matched set. Do not drive M3 screws directly into oversized insert bores. Gauge the Ø2.5 mm pilots and Ø3.4 mm clearance holes before assembly.

Print from `cad/step/*.step`. Each file is one part, already centred on the bed in its print orientation. Do not import them together: they overlap. Bambu Studio opens STEP directly. STL copies are in `cad/generated/current-model/exports/`, in the `prints` folder named by `cad/current-consumers.json`.

Start with PETG, 0.4 mm nozzle, 0.2 mm layers. Ready-to-import Bambu Studio A1 mini process and filament JSON profiles (both PETG and PLA alternatives for every custom part, plus PLA profiles for the official arm parts) are in [`cad/bambu/`](cad/bambu/README.md). Inspect every layer in the slicer.

**Suggested order.** Print the small pieces first and check them before the long prints:

1. One wheel mount and the caster mount. Check that a DIN 985 M3 locknut slides into each wheel foot without spinning. Dry-fit both ribs on the upper stationary flats with the lead exiting below. Test an M3 × 8 in a spare Ø2.5 mm PETG pilot before starting the shell.
2. `body_front_panel`, then a 25 mm-tall test strip of the shell's nose, to check that the hook slot stays open and the panel swings shut.
3. A 30 mm-tall test cut of the `chassis` shoulder pocket (in Bambu Studio), to dry-fit the `shoulder_lift` servo and its four M2 screws before committing to the full chassis print.
4. Dry-fit `chassis`, `caster_mount`, the fixed `battery_deck`, `battery_hatch` and `electronics_deck` with an inert pack. Check the push-fit hinge, swing, lower catches, panel openings, pack and cable withdrawal before any powered build.
5. `body_shell`, the longest print, with only 6 mm of bed margin.
6. Everything else, and the official parts.

Notes per part:

- **`body_shell`:** roof down. The roof-edge blends start at exactly 45°, which the checker flags (4 findings); print outer walls slowly over the first 20 mm. The first layer is large, so watch for warping. See [front panel](docs/FRONT_PANEL.md) for the hook slot.
- **`body_front_panel`:** exterior face down, no supports. Keep elephant-foot compensation on.
- **`chassis`:** floor down, 162.2 × 145.2 × 97.3 mm. Check the four Ø3.4 mm deck bores go all the way through the floor.
- **`caster_mount`:** disc down, legs up, no supports. The 1.6 mm disc has three Ø3.4 mm holes for the caster bolts; the legs have Ø2.5 mm direct-thread pilots. Check the flatness of the nut seats.
- **`battery_deck`:** underside flat on bed, pillars and hinge ears up. Check both inward-facing integral pivots, the underside catch pockets, the four Ø3.6 mm through-bores and coplanar pillar tops. Deburr all pouch and tape contact edges.
- **`battery_hatch`:** solid exterior face down, upper hinge bosses and lower catches up. Print with the matching `battery_deck`. Check the Ø3.9 mm bores and ramped catches for burrs. [Snap the hinge together](docs/REAR_CONTROLS.md) before installing the shell. Check swing and retention with an inert pack.
- **`electronics_deck`:** flat underside down, 133 × 61 × 3 mm plate with four 3 mm Pi seats pointing up (6 mm overall). Do not add spacers.
- **Pi and HATs:** no additional prints. The [four-post stack](docs/DDSM_STACK.md) uses the common mounting pattern in `electronics_deck`.
- **Wheel mounts:** recessed inboard face down, both raised stops up. Check the three Ø5.3 mm openings narrow through 90° seats to Ø2.9 mm bores. Inspect the lead opening, 5.8 × 4.35 mm locknut slots and 3 mm lands. Gauge [KA2.5 × 12 screw projection](docs/WHEEL_LINERS.md) on the first print. No wheel, tyre or hubcap is printed.
- **Gemini arms:** broad outside face down. See [Gemini mount](docs/GEMINI_MOUNT.md).
- **`wrist_camera_mount`:** flat side down, structural PETG profile. Inspect the bridge over the 23 × 9.5 mm through-slot. Drill and tap the four guides before seating the [IMX335-B](docs/WRIST_CAMERA.md) flush against the frame.

## Official SO-101 parts

Print the unmodified official STL files in `cad/print/so101/`, from [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) at commit `a758567` (Apache-2.0).

- **Six arm parts:** follow the [official printing instructions](https://github.com/TheRobotStudio/SO-ARM100#printing-the-parts): PLA+, 0.4 mm nozzle, 0.2 mm layers, 15% infill, supports where overhangs exceed 45°, no supports in horizontal screw holes. Keep the official orientation and scale. The official combined plates are larger than this bed, so arrange the parts individually.

The checker used for the custom parts cannot read STL files, so these six parts have no check result. The files under `cad/step/so101/` are CAD copies used for assembly checks, not print files.

## Print inventory

| Part | Qty | Material | Colour | File |
|---|---:|---|---|---|
| `body_shell` | 1 | PETG | chalk | `cad/step/body_shell.step` |
| `body_front_panel` | 1 | PETG | chalk | `cad/step/body_front_panel.step` |
| `chassis` | 1 | PETG | chalk | `cad/step/chassis.step` |
| `wheel_mount_left` | 1 | PETG | graphite | `cad/step/wheel_mount_left.step` |
| `wheel_mount_right` | 1 | PETG | graphite | `cad/step/wheel_mount_right.step` |
| `caster_mount` | 1 | PETG | graphite | `cad/step/caster_mount.step` |
| `battery_hatch` | 1 | PETG | graphite | `cad/step/battery_hatch.step` |
| `battery_deck` | 1 | PETG | graphite | `cad/step/battery_deck.step` |
| `electronics_deck` | 1 | PETG | graphite | `cad/step/electronics_deck.step` |
| `gemini_bracket_left` | 1 | PETG | graphite | `cad/step/gemini_bracket_left.step` |
| `gemini_bracket_right` | 1 | PETG | graphite | `cad/step/gemini_bracket_right.step` |
| `Motor_holder_SO101_Wrist` | 1 | PLA+ | chalk | `cad/print/so101/Motor_holder_SO101_Wrist.stl` |
| `Upper_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Upper_arm_SO101.stl` |
| `Under_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Under_arm_SO101.stl` |
| `Wrist_Roll_Pitch_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Wrist_Roll_Pitch_SO101.stl` |
| `Wrist_Roll_Follower_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Wrist_Roll_Follower_SO101.stl` |
| `Moving_Jaw_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Moving_Jaw_SO101.stl` |
| `wrist_camera_mount` | 1 | PETG | graphite | `cad/step/wrist_camera_mount.step` |
