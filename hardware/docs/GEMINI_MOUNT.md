# Gemini 335 mount

**Prototype.** Not printed or fit-tested.

[View the bed-oriented Gemini arm in the CAD preview](preview.html#gemini_bracket_left).

The Orbbec Gemini 335 is held behind the front panel's window by two separate printed arms, `gemini_bracket_left` and `gemini_bracket_right`. Each arm bolts to one of the camera's two rear M3 holes (45 mm apart) and to a boss on the front panel. The camera's face is parallel to the nose, 0.8 mm behind the panel, centred at Z 64 and pointing 10.3° down.

## Printing

Print one of each, broad outside face down: 59 × 27 × 15 mm, PETG. The teardrop bores roof the horizontal screw passages. No supports are specified; inspect the bearing lands in the slicer.

## Hardware

- 2 × **M3 × 6 button heads, no washers** (from the five F-M3x6 screws), camera to arms.
- 2 × M3 × 8 button-head screws (heads ≤ Ø5.7 × 1.8 mm) directly into the panel’s Ø2.5 mm PETG pilots. These longer screws are **not** for the camera.

**Orbbec allows at most 3 mm of screw into the camera.** The screw bears on the arm’s flat back, 3.6 mm from the camera mating plane: a 6 mm under-head length gives 2.4 mm nominal entry. The dimensional screen is Ø5.4–5.7 × ≤1.8 mm heads, 6.0–6.2 mm under-head length and 3.55–3.65 mm measured grip, giving 2.35–2.65 mm entry. These are not guaranteed kit dimensions. Measure protrusion from **each assembled arm**, without the camera or a washer. Do not deepen the seats or use a longer screw.

## Assembly

1. Work on the bench with the front panel off the shell. Dry-fit the button heads flat in the arms and check their protrusion.
2. Loosely attach both arms to the camera, lens side away from the arms, USB-C socket to the robot's left.
3. Offer the camera and arms up to the back of the front panel and loosely fit the two M3 × 8 screws into the panel's bosses. Both feet and both camera faces should seat without being pulled.
4. Align, then snug the camera screws. The camera's 0.4 N·m limit is a ceiling, not a tested torque for these printed seats. Then tighten the two base screws.
5. Check for rocking, cracks or whitening. Do not lift anything by the camera.
6. Fit the panel to the shell ([FRONT_PANEL.md](FRONT_PANEL.md)).

## Checks

`tools/validate_gemini.py` checks the exported STEP files. All checks of the arms, screws, seats and driver access pass, including the shell being lowered in 1 mm steps and a compact right-angle USB plug (11 mm long). For the camera screws and chassis-mounted strap heads there are also continuous, conservative bounds over the full 65 mm vertical path. The nominal gap between a camera screw head and the chassis shoulder tower during lowering is 3.81 mm in the 1 mm lowering samples (ideal Ø5.7 × 1.8 mm cylindrical head envelope, not measured hardware). At the smaller screened head OD the trimmed flat seat supports about 80% of the annulus around the clearance hole.

**A full-size right-angle USB-C plug does not fit.** A plug with a 20 mm boot overlaps the left wheel liner and the shell: 14 of its 172 checks fail. No cable is selected. Choose a compact plug and check it against the left liner before buying.

## Open

- The USB cable and its route to the Pi.
- Strength, vibration and torque of the printed seats.
- Camera calibration; see [CAMERA_CALIBRATION.md](CAMERA_CALIBRATION.md).
