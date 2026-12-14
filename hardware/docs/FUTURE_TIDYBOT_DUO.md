# TidyBot Duo — future model

**Owner-approved design direction. Engineering and build come later.** Build the single-arm **TidyBot** first. Duo has no CAD, print list or BOM, and no lift or dual-arm mechanism has been designed. See the [design lock](DESIGN_LOCK.md).

![TidyBot Duo with independently optional arms](../design/approved/tidybot-duo.png)

![TidyBot Duo working-head height range](../design/approved/tidybot-duo-height-range.png)

## The design

One shallow horizontal **working head** contains the central task camera and two independent arm docks. The complete head moves vertically on a guarded lift spine. There is no separate face, neck, rotating torso or shoulder-pan turntable. The wheels still supply heading.

Keep TidyBot’s warm chalk finish, gently sloping low base, simple wheel discs, purposeful seams and open wheel pockets. No red top button in the visual concept; stopping and power-loss protection remain engineering requirements.

### Buy one arm, add the second later

- Same base, lift, camera head and two prepared mounting positions across the range.
- Either side may carry an arm; the unused position receives a flush protective blanking cap.
- Design side-specific adapters around the real arm interfaces; the SO-101 is not symmetric, so one side cannot simply be mirrored.
- Keyed structural location, positive bolted retention, protected power/data connector and arm identification. Connectors and cosmetic caps carry no arm loads.
- Installation/removal with power isolated and lift mechanically supported—not live hot-swapping or a magnet-only connection.
- Validate left-only, right-only and dual-arm load cases independently. Software must know which arms are present, their calibration and allowed payloads.

## Provisional envelope

| Feature | Initial concept target |
|---|---:|
| Upgraded base overall footprint | Approximately **430 × 480 mm**, subject to stability and packaging work |
| Fixed spine overall height | Approximately **1,040 mm** |
| Physical shoulder-lift axis range | Approximately **300–960 mm** |
| Working-head vertical travel | Approximately **660 mm** |
| Reference table | **750 mm** high |
| Original arm pivot lengths | **116 / 135 mm**, not enlarged to human proportions |
| Task-camera location | In the moving shoulder beam, between the arm docks |

**Why a fixed spine?** It is a straightforward rail-and-carriage architecture with a credible travel envelope. The head descends, but the spine stays tall. The images do not claim that a 660 mm lift stroke disappears into the low base. A telescoping alternative would be a separate packaging and stiffness study.

A larger base is intentional. TidyBot's 168 mm body and small three-contact chassis cannot be assumed adequate for two elevated arms. The concept shows two drive wheels and rear supporting casters; support contact geometry, suspension/load sharing, drivetrain and bearing loads need a new design. Battery and other heavy components should remain low.

## Table reach: useful, but deliberately limited

The existing short arms can service **near-edge objects**, not a whole dining table from one stationary position.

With the SO-101's 116 mm and 135 mm links, a shoulder pivot 300 mm above the floor can in principle put downward-pointing jaws near the floor about 180 mm ahead, and a pivot at **960 mm** puts them just above a 750 mm table. That is the reasoning behind the height range. It is arithmetic on link lengths, not a collision-checked pose, and it does not prove clearance over a table edge or around the head and a second arm.


The supplied images illustrate independent left/right picking lanes. With fixed arm headings, two arms are **not automatically a general-purpose bimanual system**: the base cannot independently align both hands to arbitrary targets. Cloth folding, handovers or shared-object handling may need additional lateral arm freedom or another arm module. Do not claim those capabilities from the render.

## Mechanics required before CAD release

- Metal structural spine, two spaced guide rails/carriage bearings and a rigid shoulder beam resisting both forward bending and one-arm torsion. Printed covers are not the tall load-bearing column.
- Lift actuator selected for full head/arms/payload mass and duty; normally engaged brake or independently qualified anti-drop mechanism, travel limits, hard stops and position sensing. Do not assume a screw is self-locking.
- Guarded rail opening and head/base pinch region; internal supported cable chain, measured cable bend radii, and service access.
- A fresh stability/load budget for one or two arms at every height, including braking, slopes, caster load redistribution and table contact. No payload rating is established.
- Initial operating strategy: lower/retract to a checked travel pose before moving; stop and hold the base before raising and manipulating. Provide independent low-level obstacle/drop sensing because the task camera rises away from the floor.
- Set wheel-clearance targets for the new platform, then validate actual tyres, tolerances, load deflection and debris behaviour.
- New electrical, current and thermal budget. TidyBot's battery and power design cannot be assumed to support two arms and a lift.
- Sweep both arms, wrists, full grippers, head, rails, cables, tabletop edge and payloads. The image generator’s joint/cable details are not manufacturer geometry.

## References reviewed

- [Sunday Robotics — Memo](https://www.sunday.ai/): adjustable working height, low-centered wheeled stance and a considered domestic exterior. Sunday describes floor-to-high reach; that is a manufacturer claim about Memo, not evidence of TidyBot performance.
- [Weave Robotics — Isaac 1](https://www.weaverobotics.com/isaac-1): collapsible torso, wheeled home platform and modular-feeling domestic surfaces. Its published 20.5 × 22 inch footprint, 3 ft–5 ft 9 in height and six-DOF arms illustrate a larger/different system; they are not specifications transferred to TidyBot Duo.

Borrow the architectural lessons, not their faces, silhouettes or performance claims. TidyBot Duo’s distinguishing idea is the **single travelling camera-and-shoulder beam**, with optional arm modules and no separate robot face.

Approved pictures: `design/approved/tidybot-duo.png` and `design/approved/tidybot-duo-height-range.png`. They are visual references, not drawings or tested mechanisms.
