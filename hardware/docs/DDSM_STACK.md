# Pi and driver HAT stack

The chassis supports the Pi at Z36.5 mm on four hollow posts. The 58 × 49 mm mounting pattern uses X−51/+7 and Y−72.9/−23.9. Use the [fastener list](../BOM.md) and [stack section dimensions](../design/review/Review.md). Nominal geometry is not an electrical or mechanical qualification.

## Assembly, all power disconnected

1. Clear support from the four Ø5.4 mm bores. Check each 1.6 mm printed shoulder. Seat the Pi with cooler. Fit four M2.5 × 6 buttons from below into 20 mm female–female brass posts. Heads must fit Ø4.8 × 1.6 mm. Check the screw at X+7, Y−72.9 before mounting #2692; it covers this access hole.
2. Fit the lower Waveshare Bus Servo Driver HAT (A) on the standoffs. Leave its GPIO socket unmated; omit the 2×20 coupler. Use four 20 mm male–female posts with 5 mm studs down. The boards must lie flat without loading the header. Each tier assumes 4 mm across flats and ≥6 mm usable female depth. Check actual thread and insulation distances.
3. Dress the cables and seat the DDSM Driver HAT (A) components down. Leave its GPIO socket unmated. Confirm 20 mm clear at each tier. Fit one 2.7 mm ID × 5 mm OD × 0.2 mm insulating shim per top hole, not 0.5 mm washers.
4. Fit the [Gemini holder](GEMINI_MOUNT.md) and four upper M2.5 × 6 buttons. With a 1.2 mm land, shim and 1.6 mm PCB, nominal entry into brass is 3 mm. Check the tower tie and PCB are level before tightening. Stop if insulation, connector access or flatness is compromised.

## Power, ports and loom

- The UPS 5 V output feeds Pi USB-C. Both HATs connect independently over USB, not GPIO. Never tie regulator outputs together. The baseline switched XT60 branches are for drivers, not Pi power. Check [backfeed and fault behaviour](../POWER.md) including one branch off.
- Lower HAT: Type_C1, SW1 at USB, H2 to arm. Upper: ESP32-USB Type_C2, switch at ESP32. Select DDSM210 on power-up. Use separate USB data connections. Verify both cameras on the other ports together.
- Use P3/P4 four-pin TTL, not RS485. Check [DDSM210](https://www.waveshare.com/wiki/DDSM210) Tx/Rx/GND/VCC pinout and orientation, not just wire colours. Do not add a parallel motor feed. Check 11–22 V at the hubs under load; a 3S pack may drop below 11 V before a conventional cutoff.
- Lower XT60 allocation: 17.5 mm projection with a low side exit. Check both wheel lead bends, USB boots and wire slack on the actual boards. The display shows envelopes only. Confirm cooling with the shell closed.

## Evidence

The [Pi](../cad/generated/validation/pi5.json) and [HAT](../cad/generated/validation/ddsm_hat.json) checks describe nominal geometry. They do not confirm actual screw purchase, cable reach, backfeed protection, isolation, temperature or vibration performance.
