# Raspberry Pi 5 TidyBot V1 status

**Unbuilt prototype. No charging through the robot. Do not power the proposed harness before its switch, leads and fuses are selected and qualified.** V1 retains the Pi 5, Active Cooler, Waveshare Bus Servo Driver HAT (A), original body height, shoulder and casters. Cameras are the Gemini 335 and [IMX335-B](WRIST_CAMERA.md). Two enclosed [DDSM210 hubs](WHEEL_LINERS.md) have an independent [DDSM HAT above the servo HAT](DDSM_STACK.md). It has no separate onboard battery-management board or balance wiring.

## The design

A fixed shelf carries the removable 3S pack at Z36 under the Pi electronics deck at Z64. The solid flap lifts from below on a push-fit top hinge. Two integral shelf pivots remain engaged during pack service. One XT60 accepts the pack or [bench adapter](OPERATION.md). A fused ON/OFF harness feeds both HATs through a parallel Y. See [service procedure](REAR_CONTROLS.md), [power](../POWER.md) and [BOM](../BOM.md).

## Digital checks

- **Fasteners:** [wheel and mount checks](../cad/generated/validation/wheels.json) include wheel nut insertion, installed deck and caster through bolts and hatch clearance. Rear caster flange grip assumes 1.6 mm; measure it before fitting the shelf. Check the 1.6 mm disc for flex, the wheel nut slots for splitting, and direct PETG thread retention on test prints. No load or vibration testing has been performed.

- [Print check](PRINT_CHECK_FINDINGS.md): all 13 rules on 12 custom, bed-oriented STEP parts, A1 mini/PETG. The keyed round rocker bore adds no fail-level print-check finding in the roof-down orientation; the shell retains four roof-overhang findings elsewhere. Passing the bore gauge does not measure snap retention or contact ratings; the hatch and tray are not print approvals. Six official STL print definitions cannot be checked by this exact-solid tool.
- [Static assembly](../cad/generated/validation/step.json) checks 66 printed pairs (holder at nominal zero pose), solid tessellation and the upper arm in seven sampled poses. [Hatch](../cad/generated/validation/hatch.json) reports 1,931 checks with no geometric failures. These cover the continuous face, hinge installation, nominal 1.55 mm pivot engagement on each side, lower catches, swing to 94° and pack/plug withdrawal with the flap attached. Clearance to the wrapped pack path is only 0.45 mm. The model does not establish grip, force or fatigue life.
- [Pi deck](../cad/generated/validation/pi5.json): Pi hole and deck-stand geometry checked. The builder confirmed 20 mm standoff bodies on both tiers. **134 of 135 stack checks pass:** the modelled upper USB-C plug and bend overlap the rear switch reservation. Do not assume the plug fits. Check actual GPIO engagement, insulation and wire dress. Gauge cooler, screw heads, terminal boots, assembled HAT and cable service travel.
- [Front panel](../cad/generated/validation/front_panel.json), [Gemini](../cad/generated/validation/gemini.json), [liners](../cad/generated/validation/liners.json) and [wheels](../cad/generated/validation/wheels.json) keep the mechanical checks separate. Neither hub hits the modeled full-size camera boot, but the camera-end plug can still hit the shell or front panel during assembly. A compact plug reservation is not a selected cable.

## Open issues

Inspect every layer before printing. Check hinge seating, lower catch fatigue, pack retention, rocker clip and spade retention, the four shared screw seats and real pack/plug reach with inert parts. Measure support reactions with the loaded arm, horn pattern, caster height, shoulder screw engagement and PETG creep. No physical mass, runtime, payload or stability rating is established.

The harness provides neither voltage cutoff nor automatic restart inhibition. Before battery operation, verify pack protection and loaded voltage limits. Test fuse coordination, source changes, backfeed, supply foldback, motion inhibition after power returns and transients/temperatures with all five arm servos and both hubs under load. Verify HAT regulator and GPIO 5 V delivery with both cameras, the Pi USB budget and servo loss-of-host behavior. The guide does not establish physical fit of the complete loom.
