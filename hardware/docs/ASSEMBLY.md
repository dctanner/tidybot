# Assembly

**Nothing has been bought, printed, assembled or powered. This is a build plan, not a tested procedure.** Parts are in [BOM.md](../BOM.md) and [PRINTING.md](../PRINTING.md); power ratings are in [POWER.md](../POWER.md). Open issues are listed in [STATUS.md](STATUS.md).

Work through the numbered sections in order. Sections 1 to 4 are done on the bench before the robot is put together.

## 1. Check the parts and dry-fit, unpowered

Count **five** 12 V arm servos, **two DDSM210** motor wheels, a Pi 5, Active Cooler and two different Waveshare HATs. Check the rocker, fuse holder, pre-made leads and parallel Y. Dry-fit with an inert 100 × 46 × 21 mm pack gauge.

Fit the Active Cooler. Dry-fit the Pi on the deck's integral seats. Check the Bus Servo Driver HAT (A) with its header fully seated and four female–female M2.5 posts: 20 mm from Pi top to lower PCB underside. Stop if the header and posts disagree. Fit the DDSM board components down on [four 20 mm standoffs](DDSM_STACK.md) directly above the lower posts, GPIO **unmated**. Check roof, rocker, cables and pad isolation.

Dry-fit the round rocker, four insulated spades and both Y ends. Check the lower XT60 side exit, USB plugs and wire bends with the shelf and shell installed. Do not force straight plugs into the reserved space. [Panel and hatch](REAR_CONTROLS.md).

## 2. Build the power harness, all sources disconnected

Keep the battery, bench supply and boards disconnected until the [meter checks](../POWER.md) pass. The model shows connection points, not the complete wiring. No soldering or wire cutting is required.

- **Input and fuse:** Keep the single XT60 reachable through the hatch. Use the preterminated lead with its covered MINI holder on positive near the input. Check fuse access and cap clearance. The 7.5 A MINI blade is provisional. Cap the pack balance plug. For [bench power](OPERATION.md), substitute a 12 V supply with an XT60 adapter for the battery.
- **Power switch:** Meter the bare DPST rocker to find its two independent ON pairs. Connect the two positives to one pair and both negatives to the other, directly with the four insulated ¼″ spades. **Each pair takes one wire from each XT60 lead.** Check both poles open in OFF and never cross polarities. Tug-test and strain-relieve the leads. Plug the switch input directly into the fused lead’s XT60-F output.
- **XT60 Y:** Plug the parallel Y’s single male end into the switched XT60-F lead. Verify both outputs for polarity, OFF/ON continuity and absence of shorts. After qualification, plug one protected female end into each HAT’s XT60. Never use the Y for two sources.
- **Arm and wheels:** Use the leads supplied with the servos. Run one from lower H2 to the shoulder (ID 1), then daisy-chain IDs 1 → 2 → 3 → 4 → 5 with the other four. Leave H3 unused. Use two dedicated DDSM210 ports on the upper HAT, not the RS485 connectors. Verify V+, GND, TX and RX on each wheel lead.

## 3. Qualify power before connecting anything

Do not connect a pack or motor until [power qualification](../POWER.md). The harness has no low-voltage cutoff. With a protected emulator and dummy loads, check fuse coordination, both branches off in OFF and no backfeed. Expect power to return if the rocker is left ON; verify motion stays disabled after a reset. Check DC switching, inrush, terminal heating, braking and voltage at both hubs and the last servo. Load-test the lower HAT’s 5 V path before connecting the Pi. Do not power Pi USB-C. Charge only off the robot.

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

Sort the M3 button heads by length under the head: **6 mm for the rear ball and Gemini, 8 mm for caster legs, Gemini bases, wrist and body, 12 mm for wheel feet, 50 mm through the decks**. Separate the nine plain M3 nuts from the four taller wheel locknuts. Keep the motor self-tappers separate. No heat-set inserts or washers.

Test a Ø2.5 mm PETG pilot on scrap. Start an M3 × 8 squarely by hand, backing off if it binds. Use a 2 mm hex key, not a power driver. Only the six shell/panel bosses and three caster legs form threads this way. If a boss splits, spins or needs excessive torque, stop. On reassembly turn backwards until the screw finds the existing thread. Inspect retention after vibration and heat cycling.

### Chassis, drive and wheels

- Fit the two DDSM210 hubs on the bench. Disconnect power. With one pilot up and the lead down, seat both ribs on the upper stationary flats. Slide one M3 DIN 985 locknut into each foot from inboard, nylon up. Use three **KA2.5 × 12 countersunk self-tappers** per hub. Check each seated screw projects 5 mm including the point before fitting the motor. Keep the lead straight until the screws are tight, then bend it up clear of the floor. See [hub mounting and lead dress](WHEEL_LINERS.md). Offer each unit from outboard and fit two **M3 × 12 button heads** up through the floor. Check nylon engagement, then spin by hand before and after lowering the shell.
- Screw the caster mount to the floor from below with three M3 × 8 screws directly into its legs, disc uppermost. Before installing the shelf, fit the rear caster base under the disc with three M3 × 6 screws up through the flange and three plain M3 nuts on top. Check full thread engagement, ball rotation and shelf clearance. Stop if the disc bows or contacts the shelf. Fit the front caster flat under the floor using its two supplied screws and nuts. Omit caster spacers.
- Fit the fixed battery shelf loosely on the short posts after wrapping the 20 mm keeper around its waist. Before installing the shell, tilt the flap bottom out about 25° and push its top hinge bosses onto the two inward-facing shelf pivots. Check both ears spring back and the flap swings freely. Leave the pack out. The electronics deck secures both decks. See [rear hatch](REAR_CONTROLS.md).

### Deck and shoulder

- Drop the shoulder_lift servo straight into the chassis's integral shoulder tower pocket and fit all four supplied M2 servo screws through the teardrop access bores in the tower's side walls ([SHOULDER_INSERT.md](SHOULDER_INSERT.md)). Route the arm servo lead and wrist camera cable through the −X connector bay, down the internal 41° chute and out the rear arch. The shell covers the side screw bores, so fasten the servo before the shell goes on.
- Fit the electronics deck **first on the bench**: run four M2.5 × 10 screws up through the integrated seats and Pi into the supplied 20 mm female–female posts. Lower the deck onto the tray pillars at Z64. Pass four M3 × 50 bolts down through both decks and the chassis, with four M3 nuts under the floor. Hold the nuts with a 5.5 mm driver and snug evenly. Check full engagement, bowing and pack clearance. Seat the Bus Servo HAT face up on the lower 2×20 coupler.
- Fit the four standoffs directly above the lower posts. Screw the 6 mm male ends of the 20 mm M2.5 standoffs through the Bus Servo HAT into the 20 mm posts. These hold the lower board down. Start all four by hand before snugging.
- Fit the inverted DDSM board on the same four axes after dressing both boards' leads. Leave the upper GPIO socket empty. Use four more M2.5 × 10 screws, only with ≥9 mm usable thread in the upper posts. With power disconnected check the [roof and rear switch clearances](DDSM_STACK.md). The upper USB-C boot in CAD overlaps the switch allowance. Do not force the plug or press it against the terminals. Verify no unintended continuity through the hardware.

### Front panel and shell

- Fit the two Gemini arms and the camera to the front panel on the bench ([GEMINI_MOUNT.md](GEMINI_MOUNT.md)).
- Hold the panel tilted about 25° with its bottom edge outward. Hook its top tongue up behind the lip in the shell, then swing the bottom in until it lies against the shell and the four keys enter their sockets. Do not force it. See [FRONT_PANEL.md](FRONT_PANEL.md).
- The front panel is located but not retained. Fit the rocker on the rear shell first, route the detachable insulated harness clear of the hinge and lower catches, and lower the shell with all sources removed. Fit four M3 × 8 screws from below; the front two retain the panel.
- Check the hatch again with the shell fitted. Pull the bottom edge out from below, swing the flap up and hold it open. The top hinge stays attached. Lower the flap and press the bottom corners closed. Test retention with an inert pack.
- To service electronics: disconnect and remove the pack through the hatch; unplug external power and all other feeds. Support and remove the upper arm, disconnect the camera and panel loom, remove the shell screws and lift off. Do not pry out a live rocker.

### Arm

Assemble the official SO-101 follower from the upper arm outward, following the [official guide](https://github.com/TheRobotStudio/SO-ARM100) but leaving out the base and shoulder-pan parts. The shoulder_lift servo is already in the shoulder insert; fit the upper arm to it after the shell is on. The shell cannot be lifted off again until the upper arm is removed. Keep the arm supported whenever servo torque is off.

Seat the wrist holder’s two M3 nuts before installing the gripper servo. Fit the [IMX335-B and custom holder](WRIST_CAMERA.md) with power disconnected and the USB connector at the free end.

## 6. Tests before closing or operating

- Start with both cameras plugged directly into the Pi, and measure the USB current. Their combined demand may exceed the Pi's 1.6 A limit; if it does, either reduce the Gemini's laser power as a tested configuration change or fit the powered hub.
- Run cold start, reboot, replug and at least 30 minutes of both camera streams with five arm servos and two DDSM210 hubs moving under guarded conditions and Wi-Fi active. Record speeds, voltages, currents, frame rates, undervoltage and USB resets.
- With the arm supported and the wheels off the ground, check that each wheel turns the right way, then test the software e-stop, power off with the rear power switch, power-up with torque off, loss of the host connection, joint limits and feedback. Power off removes holding torque, so the arm will drop if unsupported.
- Weigh the robot and check that it does not tip with the arm reaching forward before running it unattended.
- Follow the [operation guide](OPERATION.md) for shutdown, bench supply substitution and external charging.
