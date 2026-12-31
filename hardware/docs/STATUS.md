# TidyBot · level chassis status

**Unbuilt prototype.** No qualification for power, movement or carrying loads. Use inert gauges for fit checks. No charging on the robot.

## Configuration

The level camera faces −Y. The 168 × 168 mm shell has a flat roof at Z122.5, 0.55 mm above the shoulder rim. The inner roof clears the camera top by 7.9 mm vertically. The battery sits on the floor between the wheels. The Pi, servo HAT and inverted DDSM HAT are under the one-piece Gemini holder. See the [assembly order](ASSEMBLY.md) and [chassis review](../design/review/Review.md).

## Digital checks and holds

- [Print checks](PRINT_CHECK_FINDINGS.md): seven PETG STEP parts checked, 27 warnings on the chassis and 18 on the shell. No physical print results. Inspect supports, bridging, thin walls, screw lands and latches in the slicer. Official arm STLs are unsupported by the checker.
- [Camera](GEMINI_MOUNT.md): the mounting geometry is nominal, but 132 of 180 USB plug cases failed the [clearance screen](../cad/generated/validation/gemini.json). The 20 cm cable length has been checked by the builder. Dry-fit the selected adapter and cable together to check clearance. Measure both screw projections before installation.
- [Board stack](DDSM_STACK.md): nominal geometry does not verify clearance of both unmated GPIO headers, isolation, standoff tolerances or temperatures inside the unvented shell. Fit the Pi before #2692. Check all four anchor pilots and caster seat dimensions before ordering hardware.
- [Shoulder](SHOULDER_INSERT.md): nominal 0.1 mm interference per wall. Do not force the servo. Support the arm with torque off. Verify screw access, lead clearance, retention and full travel before powered movement. Static CAD poses do not establish collision-free motion.
- **Wrist installation on hold.** A 6.0 mm screw leaves 3.905 mm to the servo in the reference model; 6.2 mm leaves 3.705 mm. Neither meets the required 4 mm. Keep the [wrist holder](WRIST_CAMERA.md) off the arm.
- Check both wheel brace contacts, actual tyre runout, caster rotation and loaded stability. Check the [rear cover](FRONT_PANEL.md), pack retention and withdrawal using an inert gauge. The candidate pack is smaller than the nominal space.

## Power and control

Reported physical wiring: UPS 5 V output to Pi USB-C, one USB link per motor board, no GPIO connections. A power warning was reported when driver power was disconnected. Cause unresolved; investigate the UPS path, USB load and backfeed before continuing setup.

The harness has no automatic undervoltage cutoff or restart inhibition. Verify the [power path](../POWER.md), branch protection, battery limits under load, DC switching, braking, USB backfeed, host loss and motion inhibition. Test cooling and USB current with both cameras and the full load before operation. Charge a removed pack only with a suitable external balance charger.
