# Gemini 335 · one-piece holder

The Gemini faces straight forward at **0° pitch**. Its nominal face centre is (0, −79.5, 99.7) mm. Use the matching `gemini_holder.step` and `body_shell.step`. The 99 × 32 mm window is centred on the housing, not on a calibrated lens location.

The top PCB sits at Z80.976. Its unmated P2 header reaches Z86.176 and sets the minimum camera height. The camera bottom at Z87.2 leaves **1.024 mm nominal clearance** to the pin tips, including during a straight insertion from the front. Measure the actual stack and pins. Stop if tolerances, solder tails or board bow consume the gap.

The two L-shaped supports are joined at PCB level by a 4 × 3.5 mm rib. Each 19 mm foot stops behind P2 and carries a 12 × 8 mm level pad centred under the housing. The supports are 45 mm apart, leaving 33 mm open. A 45° ramp at the heel clears the DC jack. Both screw axes are horizontal.

## Assembly

1. With power disconnected, finish the [board stack](DDSM_STACK.md). Confirm four insulating shims, 0.2 mm thick. Start the four M2.5 × 6 buttons through the holder and upper board. The holder must sit flat on the shims and tower, not on board components.
2. Start one K30 countersunk plastic thread-former, 3 × 8 mm including head, through the Ø3.4 mm clearance hole into the Ø2.5 mm tower pilot. Confirm the head sits flush and the assembly does not bow. Measure the actual head, tip, pilot and grip first. Test a matching coupon. This is not an M3 machine screw.
3. **Before installing the camera**, seat both M3 × 6 buttons through the vertical uprights. Measure tip projection perpendicular to the camera back: **3 mm maximum**. Nominal grip is exactly 3 mm. Reject thin seats and long screws; even a 6.2 mm screw in a 3 mm seat exceeds the limit.
4. Remove both screws, support the camera on the two pads and start the screws straight from behind. Use the short arm of a 2 mm hex key; the tower obstructs a long straight driver. Fit the camera last because it blocks holder screw access. Follow the camera maker's torque limit.

## Cable hold

Fit one Cable Matters 201313 right-angle adapter in the recessed USB-C socket, facing inward. Connect the 20 cm kenable MCA-013638 to the adapter and a Pi USB 3 port. Check the glass, plug, lead bend and strain relief through shell descent. The [digital screen](../cad/generated/validation/gemini.json) found 132 failures in 180 plug cases; it did not test this adapter and cable pair. Verify lens clearance, visibility and [calibration](CAMERA_CALIBRATION.md) with the real assembly.
