# TidyBot · Reinforced chassis and countersunk anchors

Use the matching `chassis` and `gemini_holder` files together. The chassis STL is unchanged from the individual download. Open **Level-chassis.html** in a WebGL 2 browser. Select **Top section**, **Caster section** or **Bearing faces** to inspect the joints. The assembly STEP uses mm and separate solids; purchased components are simplified envelopes.

**Hardware:** Eight M2.5 × 0.45 button-head screws, 6 mm under the head (maximum head Ø4.8 × 1.6 mm), secure the boards. Four countersunk 3 × 8 mm plastic thread-formers secure the tower and large caster. These are not M3 machine screws. The Gemini housing takes two M3 × 6 mm machine screws.

| Quantity | Location | Material before thread | Nominal entry including tip |
|---:|---|---|---:|
| 4 | Pi, from underneath | 1.6 mm printed shoulder + 1.276 mm Pi | 3.124 mm in the lower female–female standoffs |
| 4 | Holder and upper HAT, from above | 1.2 mm printed seat + **0.2 mm insulating shim** + 1.6 mm PCB | 3.0 mm in the upper brass posts |
| 1 | Holder to shoulder tower | 3.5 mm countersunk tab | 4.5 mm into the tower |
| 3 | Large caster, from below | 2 mm metal seat + assumed 1.6 mm flange | 4.4 mm into the chassis |

These are nominal dimensions, not torque or strength ratings. Measure the screw lengths, actual PCB thicknesses and usable thread depths. Do not substitute the thicker 0.5 mm washers. Make sure the holder clears the upper HAT and sits flat on the shims and tower without pulling the boards into alignment.

## Before ordering the self-tappers

- **Trial specification:** K30 plastic thread-former, 3 mm major diameter, 8 mm overall **including the head**. CAD assumes a Ø5.5 mm, 90° countersunk head. Measure the actual cone, lead and grip. Smooth screw models show nominal entry, not the number of fully formed threads. Test Ø2.5 mm pilots in matching PETG before using the printed parts.
- **Tower:** The holder has a Ø3.4 mm round clearance bore. Its cone centres the screw; no insert, slot or washer. The 5.2 mm blind pilot leaves 0.7 mm nominal tip clearance.
- **[Large Pololu #2692](https://www.pololu.com/product/2692):** The three Ø3.2 mm holes are clearance holes. The proposed Ø6 × 2 mm metal finishing washers provide a conical seat on a flat base. These washers are a space allowance, not a confirmed stock part. Check pocket diameter, flange thickness, driver access and free ball and bearing movement on the actual caster. With 4.8 mm of printed plate the nominal tip margin is just 0.4 mm. Do not omit the seats with the proposed screw length or cut into the purchased housing. Stop if the fit differs.
- **Small #955:** Mount unchanged. Select its two screws at physical fitting. Do not use the large caster screws here.

## Holder and print volume

Print **one `gemini_holder.step`**, flat mounting face down. A single 4 mm wide, 3.5 mm thick rib with 1.5 mm inside radii links the two feet at the top PCB level. The rib spans the 20.5 mm gap between the mounting rails. All material above that plane remains in two distinct L-shaped supports, with a 33 mm opening between them. No upper beam or continuous camera shelf is needed.

Local rebates lower the screw heads without thinning the main rib. The A1 mini PETG test slice estimates 7.09 g and 32 minutes for the holder. Inspect the countersink, the 1.2 mm PCB screw lands and the ends of the rib in the slicer. The holder STEP returned no print-check findings.

## How the walls work

Two curved walls run from each rear corner of the shoulder tower to the inboard face of the stationary wheel mount. They stiffen the floor and provide a compression stop high on the mount if the top tries to lean inward. Neither the hub nor the rotating tyre carries a direct wall contact. No extra fasteners or changes to the detachable mounts are required.

| Feature | Nominal CAD dimensions |
|---|---|
| Walls | 4 mm thick, flared to 6.4 mm at the floor; open at the top |
| Bearing faces | 6 × 13.25 mm each, 159 mm² per mount, from Z34.5 to Z47.75 |
| Upper contact | 24.75 mm above the floor top; zero designed gap, no preload |
| Lead lane | 12 mm between the straight ends, above the flares |
| Axial installation | At least 0.70 mm clearance for the bent jacket envelope and 1.11 mm for the plug envelope |

**Assembly and fit.** With power disconnected, load the locknuts and fit each motor to its mount on the bench. Tighten the three hub screws before bending the cable. Dress the lead upwards and slide the unit in from outside with the cable between the walls. The feet must sit flat on the floor. Use transfer marking to check both upper lands touch on each side. Do not pull a tilted or obstructed mount into place with the bolts. Turn each tyre by hand and check the lead cannot rub.

**Camber check.** Support against tipping and keep the wheels on a flat surface. With the wheels square and the robot unpowered, measure the separation of the wheel rims near the top and bottom at matching heights. Repeat with a secured, representative tower load. If the tops move inward, check for a gap at any pad, flex in the mounts or play in the hubs. The contact checks are geometric, not measurements of stiffness or load capacity.

**Chassis printing.** The A1 mini PETG test slice estimates 120.53 g and 5 h 13 min. Inspect the wall roots, cable channels, tops of the contact faces and caster support removal. The flares add material to spread load into the floor; their inside-corner warnings remain in the print report.

## Layout

Forward is −Y in CAD. The shoulder axis is at Y4, Z139.2. The entire tower, pocket, cable relief and roof opening moved 10 mm toward the camera. The motor seat remains 18.05 mm deep with a 31.6 × 24.6 mm opening. Its nominal 0.1 mm interference per wall still needs a physical fit check. Do not force the case.

The axle is at Y34, 23 mm farther back. The 135 mm track is unchanged. The axle sits 30 mm behind the shoulder and 96 mm from the grounded caster. The raised anti-tip is at Y48 to keep its screws clear of the battery ribbon. It is not a normal support contact.

The 100 × 21 × 46 mm pack stands directly on the floor between the rear tyre arcs. It spans Y55–76. The last 4.75 mm extends beyond the rear edges of the tyres toward the hatch. The extended latch arms now engage ahead of the pack, leaving continuous floor under the cells. Use the matching shell, chassis, hatch and one-piece Gemini holder.

## Connector access

The main XT60 lies flat above the insulated balance connector, forward of the battery and between the two upward-facing wheel leads. Keep slack and accessible soft pull tabs clear of the tyres. These are packaging allowances, not a qualified loom or retention system.

With the robot immobilised, support the arm, shut down the Pi and switch off. Hold both underside tabs down through the first 3° of cover movement; tilt the cover out and unhook it. Lift the main connector above the pack, bring it through the hatch and disconnect by the housings. Clear the balance connector through the same lane. Only then pull out the pack on its ribbon. Do not tug the wires. Confirm access with an inert pack: the modeled path leaves less than 1 mm above the ribbon at its closest approach.

## Pi mounting

The Pi rests on four hollow posts at Z36.5. The screw heads seat at Z34.9, inside the posts, leaving a 1.6 mm printed shoulder with a Ø2.9 mm clearance hole. Each screw enters from below, passes through the Pi and threads into the lower female–female brass post. There are no inserts in the Pi posts.

The A1 mini test slice puts support inside all four Ø5.4 mm access bores. Remove it completely, including any material under the head seats. Three bores are 14.9 mm deep; the fourth is 7.9 mm deep from the raised caster seat. Use a straight driver with at least 15 mm of slim reach. Test with an actual button head; a bulky bit holder will not fit. **Install the screw at X+7, Y−72.9 before the grounded caster.** The caster covers that access hole; remove it first for service.

## Camera mounting

The camera looks along −Y with 0° pitch. The face centre is (0, −79.5, 99.7) mm. Two 12 × 8 mm pads, 45 mm apart, seat the housing at mid-depth. Each foot reaches 19 mm from the back and ends 11 mm behind the glass, clear of the P2 header. The heels are relieved by 0.6 mm. The housing underside at Z87.2 clears the actual vendor model's pin tips by 1.024 mm nominally. Verify the real header and insulation.

The flat roof is at Z122.5. Its 2.4 mm skin sits 7.9 mm above the housing vertically; the shoulder rim at Z121.95 limits how far the roof can drop without exposing the tower. The 4.5 mm edge radius keeps the rocker bezel on the flat rear wall. Check the straight opening, leads and arm movement before closing.

- The holder lands on the four brass columns at X−51 and X+7 mm. Its +X rail extends directly to the tower boss. The round countersunk tower hole is inline with the two PCB screws, 8.8 mm beyond its nearest neighbour.
- `chassis.step` includes the hollow posts and recessed heads’ bearing surfaces. `body_front_panel.step` is the rear battery cover. Use the individual files, not the combined assembly, for slicing.

## Hardware and order — power disconnected

1. Check the caster, pilot coupons and actual fasteners as above. Dry-fit the holder and check the tower and all four PCB holes align.
2. Seat the Pi. Fit four 20 mm M2.5 female–female brass standoffs with the bottom screws above. Install the caster. Check electrical isolation at every board mounting land.
3. Mount the servo HAT using four 20 mm male–female brass standoffs with 5 mm studs. Both tiers assume 4 mm across flats and ≥6 mm usable female thread depth. Check clearance around both unmated GPIO headers; the two drivers connect via USB. Place the DDSM HAT components-down.
4. Place four insulating shims (2.7 mm ID × 5 mm OD × 0.2 mm thick) on the upper HAT. Start four M2.5 × 6 mm screws through the holder, shims and upper PCB into the upper standoffs, then start the countersunk 3 × 8 mm self-tapper into the tower. Align the feet without bowing the boards. The tower screw must sit flush.
5. Fit the Gemini last, since it blocks access to one screw. Use one M3 × 6 mm button screw per upright. Verify **3 mm maximum** projection. Use the short arm of a 2 mm L-key from behind. Route the USB elbow inward; the outward version hits the shell. Verify strain relief, housing contact and shell clearance.

## Review holds

The reserved rotating envelopes clear the shell by 0.86 mm and the pack by 5.85 mm. The pack is 1 mm from each stationary wheel mount. Check real tyre runout, motor leads and pack dimensions. The raised anti-tip now sits only 14 mm behind the axle. Confirm its engagement and the loads at all three ground contacts before driving; the longer wheelbase alone does not establish a safe reach or payload.

All seven custom STEP parts completed 13 print-check rules without failures. There were 27 chassis warnings and 18 shell warnings, including a 0.874 mm thin section and the 87 mm window bridge. Bambu Studio completed both changed-part test slices; the shell estimate was 215.88 g and 8 h 17 min. OpenGL thumbnail generation was unavailable. Inspect the layers, camera aperture, caster recess, underside screw seats and tower tie before printing. See [print findings](../../docs/PRINT_CHECK_FINDINGS.md) for locations. Verify electrical isolation, cooling without vents and the snug servo fit. No physical fit or load qualification for this layout.

TidyBot original work © 2026 Damien Tanner · CERN-OHL-P-2.0 hardware. Modified design for review. TheRobotStudio SO-101 arm (Apache-2.0); display meshes simplified. Three.js r170 (MIT). See enclosed notices.
