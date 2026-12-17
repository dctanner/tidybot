# Integral shoulder frame

**Prototype.** The builder confirmed a snug fit for the servo pocket. The open frame has not been physically load-tested. The shell does not carry arm loads.

![Chassis with integral shoulder frame](img/shoulder-insert/top.png)

## Structure

The shoulder frame, two [Gemini ears](GEMINI_MOUNT.md) and the separate centre lip print as part of the white/chalk PETG `chassis`. The SO-101 base, `shoulder_pan` servo, pan cradle and separate motor holder are omitted. The drive wheels provide heading.

- A 4 mm radius joins the 44 × 41 mm foot to the floor. Four corner columns carry the motor seat. Crossed webs surround seven openings per side, six at the rear and three below the camera. The front and rear walls around the servo have two smaller diamond openings each.
- The exterior curves continuously from Z31 to the motor surround. Inside, the hollow core rises from the floor at Z23 to a pitched ceiling at Z88. The servo floor is unbroken at Z91.45.
- The 41.7 × 31.4 mm surround ends at Z106.5, below the connectors. The unchanged roof plane is at Z114.21 at the pivot centre. Inside the straight roof opening a short lip follows the surround with 0.45 mm nominal clearance per side. The tower is below the roof, not coplanar with it. A single cutout at −X clears the leads. The [stock SO-101](../research/so101-assets.md) motor holder informed the approximately 3 mm walls and diamond openings. No stock arm part is modified.
- The `32.10 × 25.10 mm` pocket leaves `0.15 mm` nominal clearance per side at the STS3215 flanges and case walls. The central rib and cover have dedicated reliefs. Four `2.2 mm` clamp lands retain the original screw engagement. The access bores are Ø4.6 mm teardrops.

![Rear tower view](img/shoulder-insert/underside.png)

![Section through the hollow core and servo seat](img/shoulder-insert/section.png)

## External leads

Lay the servo and wrist-camera leads side by side in the straight `6.2 mm` wide, `4 mm` deep notch on the `−X` edge before lowering the shell. Route them down the outside of the tower, inside the shell. Do not thread them through the lattice. There is no enclosed cable chute, side riser or printed keeper.

The model reserves 2.2 and 3.2 mm diameters. Measure the actual leads; the notch is a locator, not a clamp or strain relief. Check connector access, bend radius and moving slack. Stop if a lead can be pulled, pinched or rubbed against the arm, lattice, roof or wheel.

## Printing and assembly

Print `chassis` floor down (162.2 × 145.2 × 86.5 mm) with the A1 mini PETG chassis profile. Inspect the 27 short rounded window crowns, cross-braces, internal roof, camera ears and servo lands. Use Bambu Studio automatic supports under the rear caster recess. The [STEP warnings](PRINT_CHECK_FINDINGS.md) are at that recess, not in the shoulder. A successful slice does not qualify load capacity or fatigue life.

![Chassis, shoulder servo and upper arm](img/shoulder-insert/assembly.png)

1. Mount the Gemini on the bare chassis before installing the decks, wheels or servo. Support the camera until both screws are secure.
2. Lower the shoulder servo into the pocket. Fit the four supplied M2 screws through the side access bores. Do not use the screws to pull a binding case into position.
3. Connect the servo lead and lay both leads in the notch. Fit the shell, then the upper arm to the horn and idler. Check clearance over the full motion range with power disconnected. Remove the upper arm before lifting the shell for service.

## Evidence and limits

The seven [upper-arm poses](../cad/generated/validation/step.json) give nominal minimum clearances of 8.25 mm to the chassis and only **0.33 mm to the shell**. The latter fails the >1 mm minimum. Check the unpowered joint for rubbing and resolve this clearance before powered use. Source tests check the servo drop-in path, pocket fit at ±0.14 and ±0.16 mm offsets, clamp lands, driver paths, notch and shell descent. These checks do not establish cable retention, assembly tolerance, layer adhesion, payload, vibration life or creep resistance.
