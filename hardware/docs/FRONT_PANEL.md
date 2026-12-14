# Front panel

**Prototype.** Not sliced, printed or fit-tested, and not independently reviewed.

![Front panel closed](img/front-panel/closed.svg)

`body_front_panel` is a flat chalk part that closes the nose of the shell. It carries the 96 × 29 mm camera window, the two front shell bosses and the two bosses for the Gemini arms. It has no visible fasteners. All four screw bosses are rectangular blocks clipped to the shell envelope. They take M3 × 8 screws directly in Ø2.5 mm PETG pilots. The roof-down main shell uses the same pilots in its ramped side bosses.

## How it holds

![Front panel swung 25° open](img/front-panel/swing.svg)

Dimensions below are in the panel's own frame: X across the nose, Y up the nose plane, Z outward. The exterior face is at Z 3.2 and the inner face at Z 0.8.

- **Width:** the whole flat nose, X ±60. The side seams sit where the flat meets the shell's corner radius.
- **Top hook:** the top edge (Y 24.9) has a 1.0 mm square land at the exterior, then flares 0.92 mm upward over 1.1 mm of depth to a 0.3 mm blunt tip. The shell has a matching lip. The visible seam is 0.25 mm; the hidden flare faces are 0.15 mm apart. Pulling the panel straight out puts the flare against the lip.
- **Bearing web:** the panel's inner face lies on a backed web in the shell (X ±44), which stops it sinking inward.
- **Four arc keys** (X ±12 and ±36; 6 mm wide, 1.8 mm tall) are sectors of a ring centred on the top exterior edge. They slide into sockets in the web as the panel swings shut and then stop it moving up, down or sideways. Clearance is 0.2 mm.
- **Closure:** nothing in the joint resists the opening swing. The two front chassis screws do that, through the bosses on the panel. The panel is therefore retained only when the shell is screwed to the chassis.

![Panel inside face, as printed](img/front-panel/panel_inside.svg)

## Printing

- Panel: exterior face down, 120 × 70.6 × 16.3 mm. The tongue and keys grow upward from the plate; no supports intended. The exact-solid preflight and exported STEP print-check report no findings (A1 mini, PETG, all 13 rules). This is not a slicer or strength check.
- Shell: the lip and web sockets print as overhangs of 45° or steeper. One checker warns about the 0.41 mm slot between the lip and the web. That slot is the hook clearance: if it fuses, the tongue will not enter. Print a test strip of the shell nose before the whole shell.
- Keep elephant-foot compensation on, so the panel's 1.0 mm land does not thicken.

## Fitting and removal

See [ASSEMBLY.md](ASSEMBLY.md#front-panel-and-shell). The panel can only be opened with the shell off the chassis.

## Checks

`tools/validate_front_panel.py`, on the exported STEP files: 470 joint checks, 0 failures. They cover the swing sampled every 0.5° to 25°, the camera, arms and screws carried through the swing, unhooking and withdrawal, retention in six directions with a keyless control, boss interfaces and the depth camera's field of view.

The same validator checks a full-size right-angle USB-C plug at the camera: 9 of its 14 checks fail. See [GEMINI_MOUNT.md](GEMINI_MOUNT.md).

## Open

- The swing and withdrawal are sampled positions, not continuous sweeps.
- Hook play, key clearance and the seam are nominal. PETG tolerance, rattle, creep and tongue strength are untested.
