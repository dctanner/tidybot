# Printing

**Prototype.** The complete assembly is unqualified. Four roof overhang findings and slicer floating-fill messages remain open. Inspect each layer in graphical preview. See [status](docs/STATUS.md).

Printer: Bambu A1 mini (180 mm bed). Every part fits a 170 × 170 × 175 mm envelope. There are 20 prints: 14 custom parts in PETG and 6 official SO-101 parts in PLA+.

## Custom parts

Use the chassis, shell, front panel, and both wheel mounts as a matched set. Use Ø2.8 mm pilots only where M3 screws form threads in PETG. Leave Ø3.4 mm through-holes, camera mounts on the bought devices and the SO-101 parts unmodified.

Print from `cad/step/*.step`. Each file is one part, already centred on the bed in its print orientation. Do not import them together: they overlap. Bambu Studio opens STEP directly. STL copies are in `cad/generated/current-model/exports/`, in the `prints` folder named by `cad/current-consumers.json`.

Start with PETG, 0.4 mm nozzle, 0.2 mm layers. Ready-to-import Bambu Studio A1 mini process and filament JSON profiles (both PETG and PLA alternatives for every custom part, plus PLA profiles for the official arm parts) are in [`cad/bambu/`](cad/bambu/README.md). Inspect every layer in the slicer.

**Suggested order.** Print the small pieces first and check them before the long prints:

Start with the optional [fit-check plate](fit-check/README.md) in structural PETG. Choose the [Gemini wing](fit-check/Gemini-only.stl) (0.3 g), [nose set](fit-check/Nose-only.stl) (5.9 g), [nose and lock set](fit-check/Retest.stl) (8.5 g) or the full plate (19.5 g). The gauges are bench tools. Keep only clips that fit and recover fully.

1. Check both clip pairs on the open frame. Test M3 × 6 in the vertical and horizontal pilot coupons. Dry-fit the wheel locknut, bolt and wrist saddle samples, then the actual parts. Test both wheel ribs on the stationary flats with the lead exiting below.
2. Check both camera screws bear flat against the wing and project no more than 3 mm past the inclined face. Repeat on the real chassis. Test the panel strip, roof slot and floor window together.
3. A 30 mm-tall test cut of the `chassis` shoulder pocket (in Bambu Studio), to dry-fit the `shoulder_lift` servo and its four M2 screws before committing to the full chassis print.
4. Dry-fit `chassis`, `battery_deck`, `battery_stop`, `battery_hatch` and `electronics_deck` with an inert pack. Check the hinge, deck locks, catches and pack withdrawal before any powered build.
5. `body_shell`, the longest print, with only 6 mm of bed margin.
6. Everything else, and the official parts.

Notes per part:

- **`body_shell`:** roof down, centred. Check the inside lip, cable relief and 0.45 mm reveal in the slicer. The upper arm has only 0.33 mm nominal clearance to the roof; inspect by hand before use and resolve the [motion hold](docs/SHOULDER_INSERT.md). The original roof-edge blends also sit at the 45° limit; print outer walls slowly over the first 20 mm. The first layer is large, so watch for warping. See [front panel](docs/FRONT_PANEL.md) for the hook slot.
- **`body_front_panel`:** exterior face down, no supports. Keep elephant-foot compensation on.
- **`chassis`:** floor down, 162.2 × 145.2 × 86.5 mm. Enable **Normal (auto)** supports, build plate only, under the Ø35.2 mm rear caster recess. Check the preview for support beneath the whole flat seat, 7 mm above the bed. No supports are modeled in the STEP or STL. Remove supports from below; clear the three Ø2.8 mm pilots without enlarging them. Inspect the tower lattice, cable notch, [Gemini ears and lip](docs/GEMINI_MOUNT.md), corner stops, side tongues and deck keys.
- **`battery_deck`:** underside flat, pillars and hinge ears up. Check inward-facing pivots, catch pockets, slide slots, side fingers and pillar tops. Deburr all pouch and tape contact edges.
- **`battery_stop`:** broad face down, flag returns up. Check it seats freely in all three pairs of grooves, without burrs.
- **`battery_hatch`:** solid exterior face down, upper hinge bosses and lower catches up. Print with the matching `battery_deck`. Check the Ø3.9 mm bores and ramped catches for burrs. [Snap the hinge together](docs/REAR_CONTROLS.md) before installing the shell. Check swing and retention with an inert pack.
- **`electronics_deck`:** underside down, 127.8 × 61 × 9 mm overall. Inspect pin tips, release windows, side fingers and two open cable saddles. Do not add spacers.
- **`pcb_clip_*`:** print four identical clips on their broad sides. Use insulating PETG. Check each slot has both round bumps and the two jaws are free. Check recovery and retention on scrap boards before fitting the [stack](docs/DDSM_STACK.md).
- **Wheel mounts:** recessed inboard face down, both raised stops up. Check the three Ø5.3 mm openings narrow through 90° seats to Ø2.9 mm bores. Inspect the lead opening, 5.8 × 4.35 mm locknut slots and flat foot seats. Gauge [KA2.5 × 12 screw projection](docs/WHEEL_LINERS.md) on the first print. No wheel, tyre or hubcap is printed.
- **`wrist_camera_mount`:** trial only. Check the [servo clearance hold](docs/WRIST_CAMERA.md) with the small saddle sample before printing the holder. Inspect the bridge over the 23 × 9.5 mm through-slot. The four camera PCB holes remain M2, not M3.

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
| `battery_hatch` | 1 | PETG | graphite | `cad/step/battery_hatch.step` |
| `battery_deck` | 1 | PETG | graphite | `cad/step/battery_deck.step` |
| `electronics_deck` | 1 | PETG | graphite | `cad/step/electronics_deck.step` |
| `battery_stop` | 1 | PETG | graphite | `cad/step/battery_stop.step` |
| `pcb_clip_front_left` | 1 | PETG | graphite | `cad/step/pcb_clip_front_left.step` |
| `pcb_clip_front_right` | 1 | PETG | graphite | `cad/step/pcb_clip_front_right.step` |
| `pcb_clip_rear_left` | 1 | PETG | graphite | `cad/step/pcb_clip_rear_left.step` |
| `pcb_clip_rear_right` | 1 | PETG | graphite | `cad/step/pcb_clip_rear_right.step` |
| `Motor_holder_SO101_Wrist` | 1 | PLA+ | chalk | `cad/print/so101/Motor_holder_SO101_Wrist.stl` |
| `Upper_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Upper_arm_SO101.stl` |
| `Under_arm_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Under_arm_SO101.stl` |
| `Wrist_Roll_Pitch_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Wrist_Roll_Pitch_SO101.stl` |
| `Wrist_Roll_Follower_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Wrist_Roll_Follower_SO101.stl` |
| `Moving_Jaw_SO101` | 1 | PLA+ | chalk | `cad/print/so101/Moving_Jaw_SO101.stl` |
| `wrist_camera_mount` | 1 | PETG | graphite | `cad/step/wrist_camera_mount.step` |
