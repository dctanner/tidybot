# Assembly

**This is a build plan, not a qualified assembly procedure.** Parts are in [BOM.md](../BOM.md) and [PRINTING.md](../PRINTING.md); power ratings are in [POWER.md](../POWER.md). Review the wrist hold and other open issues in [STATUS.md](STATUS.md).

Work through the numbered sections in order. Sections 1 to 4 are done on the bench before the robot is put together.

## 1. Check the parts and dry-fit, unpowered

Count **five** 12 V arm servos, **two DDSM210** motor wheels, a Pi 5, Active Cooler and two different Waveshare HATs. Check the rocker, fuse holder, pre-made leads and parallel Y. Dry-fit with an inert 100 × 46 × 21 mm pack gauge.

Fit the Active Cooler. Dry-fit the Pi on the four locating pins and seat the Bus Servo Driver HAT (A) on the supplied header. Dry-fit the [four printed clips](DDSM_STACK.md). Check the 20 mm clear gap at **each** tier. Stop if any clip would bend a board or load a connector. DDSM goes components down, GPIO **unmated**. Check roof, rocker, cables and pad isolation.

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

Set aside the screws needed for the arm itself. Count remaining [checked horn screws](../fit-check/README.md) toward **seven M3 × 6 button heads**: three rear caster, two wrist saddle and two Gemini. Reserve **four M3 × 12 through-bolts and four DIN 985 M3 locknuts** for the drive wheels. Keep the pointed motor self-tappers separate. No inserts or washers.

Five M3 screws use Ø2.8 mm PETG pilots. Check the vertical and horizontal test samples first, including thread retention. Leave clearance holes and bought parts untouched. Start squarely with a 2 mm hex key, not a power driver. Stop for cracking, binding or spinning. Check every snap returns fully. Never use the shell, a PCB or the pack to force a tight latch.

Mount the [Gemini on the tower](GEMINI_MOUNT.md) **before** fitting the wheels, shoulder servo, electronics or shell. With the camera off, seat both M3 × 6 buttons on the flat backs of the wings and measure tip projection past each inclined ear. Reject any that could exceed 3 mm. Remove them. Hold the camera against both ears with its rear edge on the thin 4 mm lip. Support it until both screws are secure. Use a slim 2 mm hex driver from behind.

### Chassis, drive and wheels

- Fit the two DDSM210 hubs on the bench. Disconnect power. Slide one M3 DIN 985 locknut into each foot from inboard, metal face down and nylon up. With one pilot up and the lead down, seat both ribs on the upper stationary flats. Use three **KA2.5 × 12 countersunk self-tappers** per hub. Check each seated screw projects 5 mm including the point before fitting the motor. Keep the lead straight until the screws are tight, then bend it up clear of the floor. See [hub mounting and lead dress](WHEEL_LINERS.md). Offer each unit from outboard and fit two **M3 × 12 button heads** up through the floor. Check the bolts extend past the nylon and the feet sit flat, then spin by hand before and after lowering the shell.
- Lock the caster mount from **above** the floor. Start with the three toes in the wide entries, disc uppermost. Turn **16° counterclockwise as seen from above** until the forward floor detent returns behind the stem. Check all toes beneath the floor, all three pads seated and no reverse rotation. Fit the rear caster from below with three M3 × 6 screws through the flange into the disc. Measure flange grip first: 1.6 mm gives 4.4 mm in the 4.8 mm disc. Reject projecting tips, bowing or contact with the keeper. Check ball rotation. For removal unload the caster, remove shelf and caster, ease the front detent towards the ball opening and reverse the turn. Fit the front caster flat with its two supplied screws and nuts. Omit spacers.
- Fit the fixed battery shelf with the 20 mm keeper around its waist. Set it 5 mm aft, drop the four wide openings over the lower keys and slide towards the nose until both outer spring fingers return. Verify it cannot lift or slide back. Fit the [indexed stop and push-fit hinge](REAR_CONTROLS.md) before the electronics deck. Leave the pack out.

### Deck and shoulder

- Drop the shoulder_lift servo straight into the chassis's integral shoulder tower pocket and fit all four supplied M2 servo screws through the teardrop access bores before fitting the shell ([SHOULDER_INSERT.md](SHOULDER_INSERT.md)). Lay the arm servo lead and wrist camera cable side by side into the open −X notch. Run them down the outside of the tower, inside the shell. Keep the moving cable clear of the horn and roof edge. Do not thread the leads through the lattice.
- Fit the electronics deck on the bench first. Seat the Pi on all four printed pins, USB ports to robot right. Mate the Bus Servo HAT face up on the supplied 2×20 coupler. Support the board at the intended height, not by its pins.
- Fit the inverted DDSM board after dressing the leads. Leave the upper GPIO socket empty. Support both boards parallel at the 20 mm clear gaps while aligning their mounting holes. Do not let the upper board rest on components.
- Slide the four clips onto the notched deck edges from front and rear. Feed the edges of both HATs into their slots together. Check the round bumps nest in the mounting holes from above and below, each shoe latches underneath the deck and neither board bows. Do not lever against components. Lower the completed deck onto the shelf keys 5 mm aft, slide forward and check both front fingers have latched. Dress the wires and retain separate strain relief. Check [roof and rear switch clearances](DDSM_STACK.md). The upper USB-C boot overlaps the switch allowance. Do not force it against the terminals.

### Fit the shell

- Leave the front panel off. Fit the rocker, dress the insulated harness, and check the compact Gemini cable and the leads beside the servo clear the shell. Remove all power sources. Support the camera cable independently.
- Lower the open-front shell vertically. Check both side latches return under the floor. The two front corners should land on the chassis against the solid locator shoulders. Stop if either corner rocks or the camera touches anything.

### Front panel and shell

- Hold the bottom of the panel tilted outward about 25°. Hook the upper tongue into the shell, then swing the bottom in. The four arc keys follow their sockets. Depress both horizontal tabs just enough to slip under the floor. Check both teeth have risen into their windows. Alternate light pressure at the corners: no rocking or rattle. Never pull a misaligned shell into place with these tabs. See [FRONT_PANEL.md](FRONT_PANEL.md).
- Check the hatch again with the shell fitted. Pull the bottom edge out from below, swing the flap up and hold it open. The top hinge stays attached. Lower the flap and press the bottom corners closed. Test retention with an inert pack.
- For service, disconnect all feeds and remove the pack. **Remove the panel before lifting the shell.** Press both tabs down, swing the panel out and unhook it. The camera stays on the chassis. Support and remove the upper arm. Disconnect the rocker harness, move both side tongues toward the centreline and lift the shell vertically. Release the deck fingers, slide the electronics deck 5 mm aft and lift. The shelf releases separately. Remove the decks before loosening the camera.

### Arm

Assemble the official SO-101 follower from the upper arm outward, following the [official guide](https://github.com/TheRobotStudio/SO-ARM100) but leaving out the base and shoulder-pan parts. The shoulder_lift servo is already in the shoulder insert; fit the upper arm to it after the shell is on. The shell cannot be lifted off again until the upper arm is removed. Keep the arm supported whenever servo torque is off.

**Wrist hold:** test the [IMX335-B saddle](WRIST_CAMERA.md) off the arm first. The target 3 mm projection into the follower conflicts with the modeled servo clearance requirement. Do not seat the screws on the robot until the clearance check passes. Do not use the follower allowance for the Gemini.

## 6. Tests before closing or operating

- Start with both cameras plugged directly into the Pi, and measure the USB current. Their combined demand may exceed the Pi's 1.6 A limit; if it does, either reduce the Gemini's laser power as a tested configuration change or fit the powered hub.
- Run cold start, reboot, replug and at least 30 minutes of both camera streams with five arm servos and two DDSM210 hubs moving under guarded conditions and Wi-Fi active. Record speeds, voltages, currents, frame rates, undervoltage and USB resets.
- With the arm supported and the wheels off the ground, check that each wheel turns the right way, then test the software e-stop, power off with the rear power switch, power-up with torque off, loss of the host connection, joint limits and feedback. Power off removes holding torque, so the arm will drop if unsupported.
- Weigh the robot and check that it does not tip with the arm reaching forward before running it unattended.
- Follow the [operation guide](OPERATION.md) for shutdown, bench supply substitution and external charging.
