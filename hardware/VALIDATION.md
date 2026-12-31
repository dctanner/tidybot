# Validation

**Prototype.** Initial fit feedback covers individual samples only. The assembly and powered operation remain unqualified. Current results and the wrist clearance hold are in [docs/STATUS.md](docs/STATUS.md).

## What the software checks cover

| Check | What it does | What it does not do |
|---|---|---|
| `tools/release_step.py` | Rebuilds every part from source and confirms it matches its STEP file; confirms each is one valid solid that fits the bed | Says nothing about whether the part prints |
| `tools/check_step.py` (print-check) | 13 printability rules per custom part: overhangs, bridges, floating regions, thin walls, bed fit and others | Not a slicer. Curved faces and wall thickness are sampled. Cannot read the official STL files |
| `tools/validate_step.py` | Overlap between every pair of custom parts; upper-arm clearance at seven shoulder angles | Static positions only; other arm joints are not swept |
| `tests/test_elrobot.py` | Horn bores, pitch stop, rack travel, gear clearance and holder at 19 jaw positions and 17 roll angles | Sampled only; not tooth contact, load, wear or backlash qualification |
| `tests/test_wrist.py` | IMX335-B board, lens, slot, flat rail, pilot, fastener and cable gauges | Nominal dimensions; component and plug allowances, not measured fit or optical validation |
| `tools/validate_front_panel.py` | Front panel hook, keys, swing and removal; camera field of view | Sampled positions, not continuous motion; nominal clearances |
| `tools/validate_rear_controls.py` | Push-fit hinge assembly, flap swing, lower catches, pack withdrawal and Pi/HAT/control allowances | Printed tolerances, grip and snap fatigue; real controls and stack height |
| `tools/validate_liners.py`, `validate_wheels.py`, `validate_gemini.py` | Fastener seats, clearances to wheels and servos, shell lowering, USB plug envelopes | Purchased parts are envelopes, not vendor CAD (except the wheel) |
| `tools/validate_pi5.py` | Pi mounting holes in the deck | The Pi and HAT stack itself, whose height is unknown |
| `tests/` | The above results are current, plus negative cases showing each check can fail | |

No check here is a continuous sweep, a load calculation, a tolerance study or a thermal or electrical analysis.

## What must be tested on hardware

Printing and fit:

- Slice and print each part; see the suggested order in [PRINTING.md](PRINTING.md).
- Front panel hook, camera sockets and floor tongues; hinge engagement, catch recovery and lower-edge grip; slide locks, stop retention and PCB clip creep.
- Servo horn pattern and spare screw dimensions; caster flange grip, socket stiffness and ball clearance; deck-post root strength, PETG pilot retention and deck rocking; idler screw clearance and repeatable aim; wheel locknut seating, bolt projection, runout and traction.
- IMX335-B flush seating, rear components, lens screw heads and cable travel on the wrist mount; Gemini USB plug and cable route; Pi and HAT stack under the roof.

Loads:

- Arm loads through the shoulder insert and post, including creep in PETG.
- Weigh the robot, find its centre of mass and test tipping with the arm reaching forward, braking and on slopes.

Electrical (see [POWER.md](POWER.md) and [docs/ELECTRONICS.md](docs/ELECTRONICS.md)):

- Verify the UPS 5 V output to Pi USB-C under load, including cable drop, start-up and temperatures. Both drivers use USB with GPIO headers unmated; check VBUS backfeed with each driver supply absent.
- Verify battery/bench XT60 substitution, polarity and OFF at both Y branches, bench current limit, no backfeed, pack protection, loaded voltage limits and motion inhibition after power returns, battery removal and off-robot balance charging. Fuse coordination, terminal heating and real lead reach are not established.
- Both cameras starting and streaming for at least 30 minutes with all servos active, within the Pi's USB limit.
- Servo IDs, modes, limits, wheel directions, behaviour when the host is lost.
- A task of at least 20 minutes for energy, pack behaviour and temperature rise.

Sensing:

- Camera calibration; see [docs/CAMERA_CALIBRATION.md](docs/CAMERA_CALIBRATION.md).
