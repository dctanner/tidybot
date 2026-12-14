# TidyBot — mechanical design

**Prototype CAD, revision `tidybot-v1-ddsm210`.** Nothing has been printed, assembled or load-tested; every clearance below is a nominal CAD figure. Check results and open issues are in [docs/STATUS.md](docs/STATUS.md).

Units are mm. Robot frame: +X right, +Y forward, +Z up. The nominal floor is at source Z −2 (see Drive).

**Where things live.** The geometry is in `tools/cad_*.py`, with dimensions in `tools/params.py` and placements in `tools/datums.py`. Print files are `cad/step/*.step`. See [docs/CAD_WORKFLOW.md](docs/CAD_WORKFLOW.md). Part notes: [front panel](docs/FRONT_PANEL.md), [rear controls](docs/REAR_CONTROLS.md), [shoulder insert](docs/SHOULDER_INSERT.md), [wheel liners](docs/WHEEL_LINERS.md), [Gemini mount](docs/GEMINI_MOUNT.md), [wrist camera](docs/WRIST_CAMERA.md), [printing](PRINTING.md).

**Electronics direction:** Raspberry Pi 5 with a normally mated Waveshare Bus Servo Driver HAT (A), direct USB servo interface and integrated Pi power. See [docs/ELECTRONICS.md](docs/ELECTRONICS.md) and [POWER.md](POWER.md). None of it is purchased or tested.

## Body shell: sized to a 180 mm print bed

The form is a single calm sloping body. The robot is sized around the shell so that it prints on a Bambu A1 mini.

- **Print frame:** the shell is modelled with the roof as the bed plane. Roof length along the slope and width are both 168 mm, under the project's 170 mm limit. Bed extents are **168.0 × 164.4 × 108.2 mm**.
- **Shape in the robot frame:** the roof falls from Z 132 at the vertical rear face (Y −84) to Z 102 at the nose edge (Y +81.3), a slope of 10.3°. The nose face is perpendicular to the roof, so it leans back toward the floor.
- **Roof edges:** every roof-to-wall edge is a 1.5 mm 45° chamfer at the bed, blending into a radius: R18 at the sides, R16 at the nose, R30 at the rear. The print checker flags these blends at exactly its 45° limit (4 findings); they were left as designed.
- **Wall:** 2.4 mm.
- **Openings in the main shell:**
  - open undersides for tyre contact; each side wall ends on the same Z22 plane across its wheel
  - the shoulder-insert opening in the roof
  - the front-panel opening, the full width of the flat nose (X ±60)
  - four 5 × 26 mm exhaust slots high on the rear wall (Z 80–106); the roof has no vents
  - a bottom-open U in the rear wall for the battery door, with separate panel controls above
- **Fastening:** four M3 × 8 screws come up through the chassis floor into Ø2.5 mm PETG pilots: two in bosses on the side walls behind the wheel arches (X ±76, Y −50), and two in bosses on the front panel (X ±40). There are no visible fasteners on the chalk surfaces.
- **Fitting:** the shell lowers straight down over the finished chassis. Several clearances on the way are under 1 mm.

### Front panel (screwless slot)

`body_front_panel` is a separate flat chalk part, printed exterior face down. It carries the 96 × 29 mm camera window, the two front shell bosses and the two bosses for the Gemini arms.

- Its top edge is a flared tongue that hooks behind a lip in the shell. Four arc-shaped keys on its inside face locate it. It is offered up tilted about 25° and swung shut.
- Nothing in the joint resists the opening swing. The two front chassis screws do that, so the panel is retained only once the chassis is attached.
- Service is bench-only: shell off the chassis first, then swing the panel open.

Detail and evidence: [docs/FRONT_PANEL.md](docs/FRONT_PANEL.md).

## Chassis with integral shoulder tower (printed floor-down, white/chalk PETG)

Bed extents **162.2 × 145.2 × 97.3 mm**. The chassis floor and the arm's shoulder tower are one monolithic white/chalk PETG print with zero supports: as exported it has no bridge, no flat internal ceiling and no overhang past 45°.

- **Floor:** a 3 mm plate at Z 20–23. It is clipped 0.5 mm inside the shell's inner surface and sits recessed under the shell's lower edge. A floor recess under each hub allows the tyre to project beneath the floor, while the floor beneath the integral shoulder tower is solid.
- **On the floor:**
  - integral shoulder tower with floor ribs; it is independent of the wheel brackets
  - two removable hub mounts with open lead slots, screwed to the floor from below
  - four short flared stands at X ±62, Y −68 and −35, shared by both decks. The shelf and hatch geometry are in `tools/cad_hatch.py`.
- **Caster mount:** separate disc-down rear mount, three legs. Check caster screw ends beneath the fixed shelf.
- **Decks:** four M3 × 50 bolts pass through the Pi deck, hollow shelf pillars and chassis to plain M3 nuts beneath the floor. No fastener lies under the pouch. Battery exchange leaves the stack in place; undoing these screws releases both decks.

### Rear controls

A bottom-open U in the rear wall admits the hinged battery flap. A round ON/OFF rocker sits above it at right. The battery and bench adapter use the same XT60 behind the cover. See [rear controls](docs/REAR_CONTROLS.md).

## Drive

Two [DDSM210 hub motors](docs/WHEEL_LINERS.md) run inside the removable shell on a 135 mm track. Their Ø74.5 mm tyres sit at Y11, Z35.25, leaving the nominal ground at Z−2. The level side rim is 24 mm above ground. The lower tyre is exposed beneath it. The rear caster still contacts the ground; the front anti-tip rides 1.1 mm clear. Neither caster takes spacers. Check support reactions and tipping margin with the actual arm loaded.

The [DDSM Driver HAT (A)](docs/DDSM_STACK.md) mounts above the servo HAT without changing the roof. Dedicated power/UART leads run to its DDSM210 ports; these hubs are not on the arm bus.

## Arm: SO-101 mounted at its first real joint, flush with the roof

The official **SO-101 follower** is used unscaled and with unmodified links, from TheRobotStudio SO-ARM100 at commit `a758567`. The source is `Simulation/SO101/so101_new_calib.urdf` and its meshes are vendored in `cad/vendor/so101`.

**Omitted:** the SO-101 base, `shoulder_pan` servo, mounting plate, `Rotation_Pitch_SO101`, and `Motor_holder_SO101_Base`. The wheels provide heading, and the `shoulder_lift` servo mounts directly in the chassis's integral shoulder tower.

**Forward-only shoulder.** TidyBot only picks from the floor in front of itself, so shoulder_lift is limited to **−29° … +46°** about vertical (`LIFT_RANGE = (−0.50, 0.80)` rad; the URDF allows ±100°).

- **Why this range:** tool-down picks from Y 80 to 310 mm only need about −0.5…+0.8 rad, so the upper arm never swings low over the roof.
- **What it buys:** the whole shoulder sinks into the body. The shoulder_lift axis is at **Z 127**, 52 mm lower than a pedestal mount.
- **Enforcement:** set the limit in the servo's EEPROM angle limits (min/max angle registers) as well as in software.

**Integral flush shoulder tower (merged into the white/chalk PETG `chassis`).**

- **Construction:** one continuous analytic tower rises straight from the chassis floor to a top surface on the roof plane itself, holding the `shoulder_lift` STS3215 servo directly in an integral pocket. There is no separate shoulder insert, post, cross-bolt, chassis foot fasteners, or intermediate motor holder.
- **Fit to the roof:** its top collar (`68.5 × 36.0 mm`, `X = −33.0 … +35.5`, `Y = −4.0 … +32.0`) sits flush in the matching roof opening of `body_shell` with a **0.6 mm shadow reveal** and a 0.8 mm 45° edge break, so from outside the roof reads as one continuous white/chalk surface with a single precise cut line. Keeping the front face at `Y = 32.0` leaves `3.81 mm` clearance to the Gemini camera screws during shell lowering.
- **Exposed parts:** only the `shoulder_lift` servo and the unmodified `Upper_arm_SO101` link stand proud.
- **Clearance relief:** a concentric cylindrical scoop (`R = 14.5 mm`) around the `shoulder_lift` axis runs across the collar top without cutting the roof. In the current CAD the upper arm clears the chassis tower by **2.50 mm** and the shell by **4.73 mm** over seven lift poses (`tools/validate_step.py`).
- **Servo fixing:** the servo drops straight into the pocket and fastens directly with its four supplied M2 screws through `2.2 mm` thick integral clamp lands and `Ø4.6 mm` teardrop side access bores, fitted before the shell goes on.
- **Printing:** prints as part of `chassis` floor-down (`162.2 × 148.2 × 97.3 mm`) in white/chalk PETG with **zero supports** and **0 fail, 0 warn** in `print-check`. Its lower stem ties into chassis ribs, flares ≤ 23° to the servo housing and ≤ 44.5° across the upper roof cornice, and routes cables through a 41° internal chute with no flat ceilings. See [SHOULDER_INSERT.md](docs/SHOULDER_INSERT.md).
- **Load path:** arm loads go servo → integral tower and floor ribs → chassis floor and wheels; the shell carries none.
- **Datums:** `shoulder_lift` axis at **(19.4, 14.0, 126.7)**; the 18.3 mm X offset from the cradle centre is the SO-101's own link-plane offset. Cables drop from an `8.4 × 12.8 mm` bay beside the servo's `-X` 3-pin connectors down the internal 41° chute and out a `22 mm` wide rear gabled arch (`Z 26–49`); real connector plugs and bend radii have not been fit-checked through it.
- **Joints:** shoulder_lift, elbow_flex, wrist_flex, wrist_roll and gripper use five 12 V 1:345 servos (IDs 1–5). The two DDSM210 hubs use IDs 1–2 on a separate controller.
- **Kinematics:** link lengths are 116 mm and 135 mm (official URDF). Tool-down floor picks are intended from about Y 80 mm, just ahead of the nose, out to about 310 mm; reach and arm-to-body clearance through those poses have not been checked on this CAD beyond the upper arm.
- **Reference poses:** **carry** (forearm forward, gripper hanging in front of the nose), **pick** (jaw tips 22 mm above the floor at Y 160) and **stow** (shoulder at its rear stop, forearm folded).

## Electronics deck

The 3 mm electronics deck mounts at Z64 on four outboard stands, above the Z36 pack shelf. The Pi and both HATs share four vertical axes at X −51/+7 and Y −74.5/−25.5 mm; header height, cooling and real plug fit remain to be measured. The Pi and HAT stay installed during battery service.

## Cameras

**Main: Orbbec Gemini 335** (90 × 25 × 30 mm, 97 g, [datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf)).

- **Position:** its face is parallel to the nose, so the optical axis points 10.3° down. It sits 0.8 mm behind the 2.4 mm front panel, face centre at Z 64.
- **Range:** minimum depth is 0.10–0.26 m depending on resolution, so the floor directly in front of the nose is out of range; arm picks start at Y 80.
- **Mount:** two separate printed arms bolt to the camera's rear M3 pair (45 mm apart) with M3×6 button heads, no washers, entry at most 3 mm, and to the front panel's bosses. See [docs/GEMINI_MOUNT.md](docs/GEMINI_MOUNT.md).
- **Open:** a full-size right-angle USB-C plug at the camera's left end does not clear the liner and shell in CAD. The cable is not selected.

**Wrist: Waveshare IMX335 5MP USB Camera (B)** on a custom PETG holder using the SO-101 hex-nut interface. Physical fit, cable routing and calibration are open; see [docs/WRIST_CAMERA.md](docs/WRIST_CAMERA.md).

## Battery

A factory-wired 3S LiPo sits flat behind the flap and exits straight back under the Pi deck. The upper hinge bosses push onto two integral shelf pivots before the shell is fitted. Pulling the solid flap from below releases the lower catches, not the hinge. The balance plug is insulated during operation; charge the removed pack on an external balance charger. V1 has no onboard BMS or charge path. See [power and battery limits](POWER.md).

## Mass and stability

The mass allowances in `tools/budget.py` are estimates only. Nothing has been weighed, and no centre of mass or tipping margin has been calculated for this design.

The layout is meant to keep it stable: the axle is 30 mm ahead of the body centre, the battery sits at the rear over the caster, and the front anti-tip caster catches a forward tip. An extended arm can tip the robot forward. Drive with the arm in the carry or stow pose. Reach under load, braking, acceleration and slopes need testing on the real robot.

## Assembly order

The ordered sequence with part names, fasteners and tools is in [docs/ASSEMBLY.md](docs/ASSEMBLY.md) and the build guide.
