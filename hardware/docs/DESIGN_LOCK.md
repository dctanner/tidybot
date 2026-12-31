# Design lock

The names, the visual direction and the priority below were chosen by the owner and are fixed. Dimensions and joints in the CAD may differ from the pictures where real hardware, printing or loads require it; such differences are written down in [INDUSTRIAL_DESIGN.md](../INDUSTRIAL_DESIGN.md).

| Product | Design | Priority |
|---|---|---|
| **TidyBot** | Single arm on a level body | **Build now** |
| **TidyBot Duo** | Moving camera-and-shoulder head with one or two arms | Future; see the [brief](FUTURE_TIDYBOT_DUO.md) |

Approved pictures: [TidyBot](../design/approved/tidybot.png), [Duo](../design/approved/tidybot-duo.png), [Duo height range](../design/approved/tidybot-duo-height-range.png). Their hashes are in [`selection.json`](../design/approved/selection.json). Do not regenerate or replace them without a new owner decision. They are pictures, not drawings.

## What is locked for TidyBot

- **Body:** a warm chalk one-piece shell with a level roof and a separate [rear battery cover](FRONT_PANEL.md). No visible fasteners on chalk surfaces.
- **Arm:** four SO-101 links from shoulder_lift through wrist pitch, with a NormaCore ElRobot parallel gripper. No pan actuator; the wheels give heading.
- **Drive:** two enclosed DDSM210 hub motors with integral tyres, not arm-bus servos.
- **Cameras:** Orbbec Gemini 335 at 0° pitch on the low stack holder; Waveshare IMX335 5MP USB Camera (B), SKU 26719, with the custom ElRobot idler bracket (fit on hold).
- **Electronics:** Raspberry Pi 5 with a Waveshare Bus Servo Driver HAT (A) for five arm servos and DDSM Driver HAT (A) above it. Separate USB links; both GPIO headers unmated. UPS 5 V output feeds Pi USB-C.
- **Controls:** rear round ON/OFF rocker and removable cover. One XT60 behind the cover for battery or bench power. No roof button, onboard charging or dedicated emergency stop.
- **Cooling:** the enclosure is unvented; thermal performance is unqualified.
- **Scope:** uses a room bin. No onboard bin, tracks, lift or second arm.

## Rules for printable parts

- Each printed part is its own STEP file in print orientation, one valid solid, listed with hashes in `cad/generated/step-manifest.json`.
- Every part fits the Bambu A1 mini: within 170 × 170 × 175 mm, at least 5 mm from the bed edge.
- Custom parts are PETG. Official SO-101 parts are printed unmodified in PLA+ in the orientation upstream recommends. Arm parts are never scaled.
- Purchased items (servos, cameras, wheels, casters, batteries, fasteners) are never in the print list.
- Run all 13 print-check rules on each part in its print orientation. Report failures; do not relax settings to pass.
- Meshes are not converted to solids to get them through a check.

How to change the CAD is in [CAD_WORKFLOW.md](CAD_WORKFLOW.md). Current results are in [STATUS.md](STATUS.md).

## What this is not

"Build now" sets the priority for development and prototype printing. It is not approval to manufacture, and not a statement about payload, autonomy or safety around people.
