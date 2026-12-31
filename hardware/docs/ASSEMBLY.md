# Assembly

**This is a build plan, not a qualified assembly procedure.** Parts are in [BOM.md](../BOM.md) and [PRINTING.md](../PRINTING.md); power ratings are in [POWER.md](../POWER.md). Review the wrist hold and other open issues in [STATUS.md](STATUS.md).

Work through the numbered sections in order. Sections 1 to 4 are done on the bench before the robot is put together.

## 1. Check the parts and dry-fit, unpowered

Count **five** 12 V arm servos, **two DDSM210** motor wheels, a Pi 5, Active Cooler and two different Waveshare HATs. Check the rocker, fuse holder, pre-made leads and parallel Y. Dry-fit with an inert 100 × 46 × 21 mm pack gauge.

Fit the Active Cooler. Dry-fit the Pi on its four hollow posts and verify that both [brass standoff tiers](DDSM_STACK.md) leave 20 mm clear. Do not install the stacking header. Both GPIO headers stay **unmated**. DDSM goes components down. Check electrical isolation under the camera holder. Confirm the 0.2 mm shims, 6 mm M2.5 buttons and countersunk anchors against the [chassis review](../design/review/Review.md).

Dry-fit the rocker, insulated spades and both Y ends. Check the XT60 side exit, lead bends and [rear battery access](REAR_CONTROLS.md). Keep power disconnected.

Label three **kenable MCA-013638** cables (USB-A to USB-C, 20 cm, 5 Gbps): lower Bus Servo HAT Type_C1, upper DDSM HAT ESP32-USB Type_C2 and Gemini 335. Connect each HAT directly to its own Pi USB-A port. Check the upper plug clears the insulated switch terminals. Keep the wrist camera’s supplied cable separate.

## 2. Build the power harness, all sources disconnected

Keep the battery, bench supply and boards disconnected until the [meter checks](../POWER.md) pass. The model shows connection points, not the complete wiring. No soldering or wire cutting is required.

- **Input and fuse:** Keep the single XT60 reachable through the hatch. Use the preterminated lead with its covered MINI holder on positive near the input. Check fuse access and cap clearance. The 7.5 A MINI blade is provisional. Cap the pack balance plug. For [bench power](OPERATION.md), substitute a 12 V supply with an XT60 adapter for the battery.
- **Power switch:** Meter the bare DPST rocker to find its two independent ON pairs. Connect the two positives to one pair and both negatives to the other, directly with the four insulated ¼″ spades. **Each pair takes one wire from each XT60 lead.** Check both poles open in OFF and never cross polarities. Tug-test and strain-relieve the leads. Plug the switch input directly into the fused lead’s XT60-F output.
- **XT60 Y:** Plug the parallel Y’s single male end into the switched XT60-F lead. Verify both outputs for polarity, OFF/ON continuity and absence of shorts. After qualification, plug one protected female end into each HAT’s XT60. Never use the Y for two sources.
- **Arm and wheels:** Use the leads supplied with the servos. Run one from lower H2 to the shoulder (ID 1), then daisy-chain IDs 1 → 2 → 3 → 4 → 5 with the other four. Leave H3 unused. Use two dedicated DDSM210 ports on the upper HAT, not the RS485 connectors. Verify V+, GND, TX and RX on each wheel lead.

## 3. Qualify power before connecting anything

Do not connect a pack or motor until [power qualification](../POWER.md). The harness has no low-voltage cutoff. With a protected emulator and dummy loads, check fuse coordination, both branches off in OFF and no backfeed. Expect power to return if the rocker is left ON; verify motion stays disabled after a reset. Check DC switching, inrush, terminal heating, braking and voltage at both hubs and the last servo. The physical build uses UPS 5 V output to Pi USB-C, not HAT power through GPIO. Qualify this supply and cable independently under load. Do not use the motor-harness voltage for Pi power. Charge only off the robot.

## 4. Software, USB identities and single-servo setup

Install 64-bit Raspberry Pi OS. Give both HAT serial ports and the IMX335-B video node stable names. Use the lower board’s Type_C1/U1 with SW1 at USB, not Type_C2 or GPIO UART.

After power qualification, enable the Pi's high-current USB mode. Fit one servo at a time, unloaded, with torque off and a limited supply. Set 1,000,000 baud and unique IDs:

| ID | Joint | Mode |
|---:|---|---|
| 1 | shoulder_lift | position |
| 2 | elbow_flex | position |
| 3 | wrist_flex | position |
| 4 | wrist_roll | position |
| 5 | gripper | position |

Read back ID, mode and baud for each before joining the bus. Calibrate before fitting horns under load. Set and check the shoulder limits (−29° to +46°) in the servo and in software before any loaded motion.

The DDSM HAT is a **separate USB device and address space**, not arm bus IDs 6 and 7. Use the ESP32-USB port at 115200 baud with the switch at ESP32; select DDSM210 (`{"T":11002,"type":210}`) on each power-up. With the chassis supported and wheels clear, commission only one hub at a time (ID 1 left, 2 right). Read back each ID before connecting both. In speed mode commands are in **0.1 rpm**, not rpm. Configure and test a finite heartbeat timeout before issuing a motion command. The Feetech real-wheel backend is not compatible; keep autonomous drive disabled until a DDSM-specific backend, direction, stop and host-loss behavior are tested.

## 5. Mechanical assembly

Work unpowered. Forward is −Y, toward the camera. Use [matching hardware](../BOM.md) and an inert pack gauge. Stop for interference, binding, cracked plastic or a board that does not lie flat.

### Pi and chassis

- **Bottom screws:** Clear all four Ø5.4 mm access bores. Seat the Pi at Z36.5, USB ports toward +X. Insert four M2.5 × 6 buttons from below through the posts and Pi into four 20 mm female–female brass standoffs. Check isolation and thread depth.
- **Access check:** Fit the screw at X+7, Y−72.9 before the large caster. The caster blocks the driver path. Use a slim straight driver with at least 15 mm reach.

### Caster seats

- **Large caster:** At the camera end (Y−62), dry-fit #2692 from below. Clear support without opening the pilots. Confirm the flange lies flat and the ball and bearings move freely.
- **Metal seats:** Trial only. Confirm three Ø6 × 2 mm metal cone seats and a 1.6 mm flange before trying three 90° K30 plastic thread-formers, 3 × 8 mm including head. Test Ø2.5 mm pilots in matching PETG first. Only 0.4 mm nominal tip margin remains. Do not omit the seats, cut the housing or substitute M3 screws. Stop if the grip differs.
- **Anti-tip:** Check the two supplied #955 fasteners at Y48 for reach, retention and ribbon clearance. No K30 screws here. The ball should clear level ground by 1.1 mm. Next, fit both [reinforced wheel mounts](WHEEL_LINERS.md).

### Shoulder and stack

- **Shoulder:** Check the [servo pocket](SHOULDER_INSERT.md) and lead exit before fitting the upper boards. There is nominal interference; do not force the case. Verify screw access, retention and free movement with the arm supported.
- **Board stack:** Place the servo HAT face up on the posts with its GPIO socket unmated. Each HAT has its own USB data cable to the Pi. Secure it with four 20 mm male–female brass posts, 5 mm studs down. Check lead access, then place the DDSM HAT components down, GPIO unmated. Verify [both gaps](DDSM_STACK.md).
- **Holder:** Put four 0.2 mm insulating shims on the upper board. Start four M2.5 × 6 buttons through the one-piece holder, shims and PCB into the brass posts. Start the countersunk K30 3 × 8 at the tower. Check the head sits flush and the feet bear evenly without bowing the boards.
- **Camera:** Fit it last because it blocks the holder screws. Slide it straight in from the front on both level pads. Check that the P2 pin tips clear the housing (1.024 mm nominal) and the camera sits level without loading the header. Use two M3 × 6 screws from behind. Measure [projection](GEMINI_MOUNT.md) first: **3 mm maximum**.
- **Gemini USB:** Fit one inward-facing 90° USB-C adapter from the **Cable Matters 201313** kit (40 Gbps) at the camera. Run the third kenable cable from the adapter to a Pi USB 3 port. Check the [rear controls](REAR_CONTROLS.md) and [harness](ELECTRONICS.md) before closing.

### Fit the shell

Leave the rear cover off and all power disconnected. Fit the rocker, dress the insulated harness, support the USB lead independently and keep the upper arm off. Lower the shell vertically over the tower. Check both floor latches return, the camera clears the opening and the tyres rotate freely. Stop if the shell rocks or catches. Test with an inert gauge only.

### Rear cover

- Hold the bottom of `body_front_panel` about 25° outward at the **rear**. Hook its upper tongue, guide the four curved keys into their seats and swing the bottom inward. Check both underside tabs return into their windows. Never force the catches against the pack.
- Support the arm, immobilise the wheels and remove all power for service. Hold both tabs down through the first 3° of movement, tilt out and unhook. Test [connector and pack withdrawal](REAR_CONTROLS.md) with a dummy. Before lifting the shell remove the cover, pack and upper arm, disconnect the rocker and release the side catches.

### Arm

Support the unpowered arm. Fit the upper arm after closing the shell. Follow [SO-101](https://github.com/TheRobotStudio/SO-ARM100) from joint 2 through the wrist roll horn only. Omit the pan assembly, wrist roll follower and hinged jaw. Remove the upper arm before lifting the shell.

![ElRobot mounted on the SO-101 wrist and rack detail; display colours only](img/TidyBot-ElRobot.png)

Use the [NormaCore manual](../cad/sources/normacore/Gripper_ElRobot.pdf), SO-101 column, with the [matched ElRobot prints](../PRINTING.md#elrobot-parallel-gripper).

1. Secure the wrist roll horn to ID 4 first. At nominal zero the jaws open vertically, the idler faces robot −X and the rear stop is opposite the pitch tab. Attach the base with four M3 × 8 on the 14 mm bolt circle. Never file off either stop.
2. Seat the idler as drawn. Plug the lead into ID 5, seat the motor, and secure the motor and wire bracket with two M2 × 6 self-tappers each. Check for trapped wires.
3. Secure the drive horn with one M3 × 8. Mesh both racks at equal extension on the pinion. Fasten the pinion with four M3 × 8. Check both jaw rims move equally about the axis. If they bind, skip teeth or reach the ends at different times, stop and recheck indexing, support residue and pitch.
4. Skip the camera steps. Fit both shields with one M2 × 6 self-tapper each. The [IMX335-B holder](WRIST_CAMERA.md) is a bench reference only; its screws fail the servo clearance requirement.

The model uses a **0–54 mm** rim gap and a **−100° to +130°** roll window. These are not hardware commands. With power isolated, check every stop, cable loop and fastener, including the small pitch-tab clearance. Recheck mass, stability, backlash and load limits. Before any motion qualification, measure IDs 4 and 5 again: direction, zero, soft limits inside the stops, safe torque and aperture versus feedback. Do not replay stock calibration or earlier trajectories.

## 6. Tests before closing or operating

- **Shell off:** Inspect the Pi, two standoff tiers and camera support. This cutaway hides the enclosure and rocker, not an instruction to lift the shell over the arm.
- **Battery side:** Check the floor-mounted pack gauge, retrieval ribbon and wheel clearance from the rear. Verify access before connecting any power.

The following tests require prior power qualification and a guarded setup. Do not energise the unqualified prototype.

- Start with both cameras plugged directly into the Pi, and measure the USB current. Their combined demand may exceed the Pi's 1.6 A limit; if it does, either reduce the Gemini's laser power as a tested configuration change or fit the powered hub.
- Run cold start, reboot, replug and at least 30 minutes of both camera streams with five arm servos and two DDSM210 hubs moving under guarded conditions and Wi-Fi active. Record speeds, voltages, currents, frame rates, undervoltage and USB resets.
- With the arm supported and the wheels off the ground, check that each wheel turns the right way, then test the software e-stop, power off with the rear power switch, power-up with torque off, loss of the host connection, joint limits and feedback. Power off removes holding torque, so the arm will drop if unsupported.
- Weigh the robot and check that it does not tip with the arm reaching forward before running it unattended.
- Follow the [operation guide](OPERATION.md) for shutdown, bench supply substitution and external charging.
