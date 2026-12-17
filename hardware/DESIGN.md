# TidyBot — mechanical design

**Prototype CAD, revision `tidybot-v1-ddsm210`.** Bench samples do not qualify the full assembly; clearances below are nominal. Check results and open issues are in [docs/STATUS.md](docs/STATUS.md).

Units are mm. Robot frame: +X right, +Y forward, +Z up. The nominal floor is at source Z −2 (see Drive).

**Where things live.** The geometry is in `tools/cad_*.py`, with dimensions in `tools/params.py` and placements in `tools/datums.py`. Print files are `cad/step/*.step`. See [docs/CAD_WORKFLOW.md](docs/CAD_WORKFLOW.md). Part notes: [front panel](docs/FRONT_PANEL.md), [rear controls](docs/REAR_CONTROLS.md), [shoulder insert](docs/SHOULDER_INSERT.md), [wheel liners](docs/WHEEL_LINERS.md), [Gemini mount](docs/GEMINI_MOUNT.md), [wrist camera](docs/WRIST_CAMERA.md), [printing](PRINTING.md).

**Electronics direction:** Raspberry Pi 5 with a normally mated Waveshare Bus Servo Driver HAT (A), direct USB servo interface and integrated Pi power. See [docs/ELECTRONICS.md](docs/ELECTRONICS.md) and [POWER.md](POWER.md). None of it is purchased or tested.

## Body shell: sized to a 180 mm print bed

The form is a single calm sloping body. The robot is sized around the shell so that it prints on a Bambu A1 mini.

- **Print frame:** the shell is modelled with the roof as the bed plane. Roof length along the slope and width are both 168 mm, under the project's 170 mm limit. Bed extents are **168.0 × 164.4 × 112.3 mm**.
- **Shape in the robot frame:** the roof falls from Z 132 at the vertical rear face (Y −84) to Z 102 at the nose edge (Y +81.3), a slope of 10.3°. The nose face is perpendicular to the roof, so it leans back toward the floor.
- **Roof edges:** every roof-to-wall edge is a 1.5 mm 45° chamfer at the bed, blending into a radius: R18 at the sides, R16 at the nose, R30 at the rear. The print checker flags these blends at exactly its 45° limit (4 findings); they were left as designed.
- **Wall:** 2.4 mm.
- **Openings in the main shell:**
  - open undersides for tyre contact; the sides, front panel and rear flap all end at Z17.873, covering the 20–23 mm floor edge
  - the shoulder-insert opening in the roof
  - the front-panel opening, the full width of the flat nose (X ±60)
  - four 5 × 26 mm exhaust slots high on the rear wall (Z 80–106); the roof has no vents
  - a bottom-open U in the rear wall for the battery door, with separate panel controls above
- **Fastening:** two releasable side tongues at X ±76, Y −47.5 and two horizontal tabs under the nose at X ±40. Corner seats at Y55 take the panel reaction. No metal shell fasteners.
- **Fitting:** the shell lowers straight down over the finished chassis. Several clearances on the way are under 1 mm.

### Front panel (screwless slot)

`body_front_panel` is a separate chalk part, printed exterior down. It carries the 96 × 29 mm camera opening and two 8 × 1.6 mm horizontal tabs, not the camera.

- Its top edge is a flared tongue that hooks behind a lip in the shell. Four arc-shaped keys on its inside face locate it. It is offered up tilted about 25° and swung shut.
- The two horizontal tabs lock beneath the chassis, seating the shell on the two front stops. The joint targets contact at the seated faces with no nominal slack.
- Service is bench-only: release the tabs and remove the panel before lifting the shell. The camera stays fixed.

Detail and evidence: [docs/FRONT_PANEL.md](docs/FRONT_PANEL.md).

## Chassis with integral shoulder tower (printed floor-down, white/chalk PETG)

Bed extents **162.2 × 145.2 × 86.5 mm**. The floor and shoulder tower form one white/chalk PETG print. Use automatic build-plate supports under the rear caster recess. Inspect the lattice windows and vaulted ceiling.

- **Floor:** a 3 mm plate at Z 20–23. It is clipped 0.5 mm inside the shell's inner surface and sits recessed under the shell's lower edge. A floor recess under each hub allows the tyre to project beneath the floor, while the floor beneath the integral shoulder tower is solid.
- **On the floor:**
  - hollow shoulder tower with a radiused foot, independent of the wheel brackets
  - two removable hub mounts with open lead slots, each secured by two M3 × 12 through-bolts and two captive DIN 985 nylon-insert locknuts
  - four flared stands at X ±66.5, Y −68 and −36.8. The shelf carries the upper keys at X ±58.6 on the same rows.
- **Rear caster:** a radiused socket is integral to the floor. The Ø35.2 mm opening locates the flange against a flat seat 7 mm above the floor underside. Three M3 × 6 screws engage Ø2.8 mm pilots through the 4.8 mm seat. Check tip clearance to the keeper.
- **Decks:** independent 5 mm sliding joints with rigid heads and two spring fingers per deck. The upper deck traps an indexed battery stop. No fastener under the pouch. See `tools/cad_locks.py` and `tools/cad_hatch.py`.

### Rear controls

A bottom-open U in the rear wall admits the hinged battery flap. A round ON/OFF rocker sits above it at right. The battery and bench adapter use the same XT60 behind the cover. See [rear controls](docs/REAR_CONTROLS.md).

## Drive

Two [DDSM210 hub motors](docs/WHEEL_LINERS.md) run inside the removable shell on a 135 mm track. Their Ø74.5 mm tyres sit at Y11, Z35.25, leaving the nominal ground at Z−2. The level side rim is 19.87 mm above ground. The lower tyre is exposed beneath it. The rear caster still contacts the ground; the front anti-tip rides 1.1 mm clear. Neither caster takes spacers. Check support reactions and tipping margin with the actual arm loaded.

The [DDSM Driver HAT (A)](docs/DDSM_STACK.md) mounts above the servo HAT without changing the roof. Dedicated power/UART leads run to its DDSM210 ports; these hubs are not on the arm bus.

## Arm: SO-101 mounted at its first real joint, flush with the roof

The official **SO-101 follower** is used unscaled and with unmodified links, from TheRobotStudio SO-ARM100 at commit `a758567`. The source is `Simulation/SO101/so101_new_calib.urdf` and its meshes are vendored in `cad/vendor/so101`.

**Omitted:** the SO-101 base, `shoulder_pan` servo, mounting plate, `Rotation_Pitch_SO101`, and `Motor_holder_SO101_Base`. The wheels provide heading, and the `shoulder_lift` servo mounts directly in the chassis's integral shoulder tower.

**Forward-only shoulder.** TidyBot only picks from the floor in front of itself, so shoulder_lift is limited to **−29° … +46°** about vertical (`LIFT_RANGE = (−0.50, 0.80)` rad; the URDF allows ±100°).

- **Why this range:** tool-down picks from Y 80 to 310 mm only need about −0.5…+0.8 rad, so the upper arm never swings low over the roof.
- **What it buys:** the whole shoulder sinks into the body. The shoulder_lift axis is at **Z 127**, 52 mm lower than a pedestal mount.
- **Enforcement:** set the limit in the servo's EEPROM angle limits (min/max angle registers) as well as in software.

**Integral open-frame shoulder tower (merged into the white/chalk PETG `chassis`).**

- **Construction:** the lattice flows into a `41.7 × 31.4 mm` surround, ending below the servo connectors at Z106.5.
- **Fit to the roof:** the straight 42.6 × 32.3 mm opening follows the case-width tower with 0.45 mm clearance per side, plus a 4.9 mm local relief for the −X leads. The roof is a single uninterrupted plane up to the cut edge. A 1.8 mm thick return on the inside extends down to Z105.5 around the tower. The shell does not locate or support the servo.
- **Exposed parts:** only the `shoulder_lift` servo and the unmodified `Upper_arm_SO101` link stand proud.
- **Clearance:** the upper arm clears the chassis tower by **8.25 mm** but the shell by only **0.33 mm** over seven lift poses. That fails the >1 mm gate in `tools/validate_step.py`. Limiting forward motion does not move the circular cheeks away from the roof. Do not power the arm until clearance is resolved.
- **Servo fixing:** the servo drops straight into the pocket and fastens directly with its four supplied M2 screws through `2.2 mm` thick integral clamp lands and `Ø4.6 mm` teardrop side access bores, fitted before the shell goes on.
- **Printing:** the tower prints as part of `chassis` floor-down. See [print findings](docs/PRINT_CHECK_FINDINGS.md) and [SHOULDER_INSERT.md](docs/SHOULDER_INSERT.md).
- **Load path:** the full servo seat bears on a vaulted core. Four corner columns and X-braced sides carry loads down to a 44 × 41 mm foot with a 4 mm root radius. The shell does not support the arm.
- **Datums:** `shoulder_lift` axis at **(19.4, 14.0, 126.7)**; the 18.3 mm X offset from the cradle centre is the SO-101's own link-plane offset. Both leads sit side by side in an open 6.2 mm notch beside the servo's `-X` connectors, then run down the outside of the tower inside the shell. Check the actual plugs, bend radii, retention and arm travel.
- **Joints:** shoulder_lift, elbow_flex, wrist_flex, wrist_roll and gripper use five 12 V 1:345 servos (IDs 1–5). The two DDSM210 hubs use IDs 1–2 on a separate controller.
- **Kinematics:** link lengths are 116 mm and 135 mm (official URDF). Tool-down floor picks are intended from about Y 80 mm, just ahead of the nose, out to about 310 mm; reach and arm-to-body clearance through those poses have not been checked on this CAD beyond the upper arm.
- **Reference poses:** **carry** (forearm forward, gripper hanging in front of the nose), **pick** (jaw tips 22 mm above the floor at Y 160) and **stow** (shoulder at its rear stop, forearm folded).

## Electronics deck

The 3 mm electronics deck mounts at Z64 on four outboard stands, above the Z36 pack shelf. Four printed clips support the Pi and both HATs at X −51/+7 and Y −72.9/−23.9 mm. Check header height, cooling and plug fit. The boards stay installed during battery service.

## Cameras

**Main: Orbbec Gemini 335** (90 × 25 × 30 mm, 97 g, [datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf)).

- **Position:** its face is parallel to the nose, so the optical axis points 10.3° down. It sits 0.8 mm behind the 2.4 mm front panel, face centre at Z 64.
- **Range:** minimum depth is 0.10–0.26 m depending on resolution, so the floor directly in front of the nose is out of range; arm picks start at Y 80.
- **Mount:** two inclined ears grow out of the tower sides. A separate 20 mm wide lip on its front locates the camera. Insert M3 × 6 buttons straight from behind, 45 mm apart, through plain Ø3.4 bores in the 3 mm ears. Measure each projection: 3 mm nominal is also the maximum. See [docs/GEMINI_MOUNT.md](docs/GEMINI_MOUNT.md).
- **Open:** a full-size right-angle USB-C plug at the camera's left end does not clear the liner and shell in CAD. The cable is not selected.

**Wrist: Waveshare IMX335 5MP USB Camera (B)** on a custom PETG saddle. An integral hook captures the fixed follower edge. The 3 mm tip reach is a trial: assembly is on hold for the [servo clearance check](docs/WRIST_CAMERA.md).

## Battery

A factory-wired 3S LiPo sits flat behind the flap and exits straight back under the Pi deck. The upper hinge bosses push onto two integral shelf pivots before the shell is fitted. Pulling the solid flap from below releases the lower catches, not the hinge. The balance plug is insulated during operation; charge the removed pack on an external balance charger. V1 has no onboard BMS or charge path. See [power and battery limits](POWER.md).

## Mass and stability

The mass allowances in `tools/budget.py` are estimates only. Nothing has been weighed, and no centre of mass or tipping margin has been calculated for this design.

The layout is meant to keep it stable: the axle is 30 mm ahead of the body centre, the battery sits at the rear over the caster, and the front anti-tip caster catches a forward tip. An extended arm can tip the robot forward. Drive with the arm in the carry or stow pose. Reach under load, braking, acceleration and slopes need testing on the real robot.

## Assembly order

The ordered sequence with part names, fasteners and tools is in [docs/ASSEMBLY.md](docs/ASSEMBLY.md) and the build guide.
