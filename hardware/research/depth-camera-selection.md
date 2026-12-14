# Front depth camera selection — Orbbec Gemini line (Nov 2026)

**Requirement:** low front RGB-D camera on TidyBot (Pi 5, USB). It must (1) see walls, furniture edges and doorways well enough to know where the room boundaries are, without precise SLAM; (2) find kids' toys on the floor; (3) give depth for grasping close in front of the robot and for placing toys in a box. It should be the **cheapest and most compact** option that does this.

## Candidates (Orbbec US store list prices, checked 2026-11-10)

| Model | Price | Size W×H×D / weight | Depth tech | Range (ideal) | Min-Z | Fit for TidyBot |
|---|---|---|---|---|---|---|
| Gemini 215 | $218 | — | Active stereo, scanner | 0.15–0.7 m (0.2–0.5) | 0.15 m | ❌ Too short to see room edges |
| Gemini 305 | $229 | **42×42×23 mm / 68 g** | **Passive** stereo, 18 mm baseline | 0.04–1.0 m (0.07–0.5) | 0.04 m | ❌ Can't see walls; passive depth fails on plain walls and floors |
| **Gemini 2** | **$234** | 90×25×30 mm / 98 g | Active stereo IR, 50 mm baseline | 0.15–10 m (0.2–5) | 0.15 m | ✅ **Cheapest that meets all three requirements** |
| Gemini 335 | $264 | 90×25×30 mm / 97 g | Active + passive stereo, 50 mm | 0.10–20 m (0.26–3) | 0.10–0.26 m (depends on resolution) | ✅ Better in sunlight, newer platform |
| Gemini 336 | $284 | 90×25×30 mm / 99 g | 335 plus an IR-pass filter | same as 335 | same as 335 | ⚠️ The filter is meant for glare-heavy scenes; not worth it indoors |
| Gemini 335L / 2L | $359 / — | 124 mm wide, 133–152 g | Long baseline | 0.17–20 m | 0.17–0.2 m | ❌ Bigger, dearer, worse close up |
| Astra Mini Pro (not Gemini) | $150 | small | Structured light, USB 2 | 0.6–5 m | **0.6 m** | ❌ Can't see toys inside grasp range |

## Recommendation

**Keep the Orbbec Gemini 2 ($234).** It is the cheapest and smallest Gemini that covers the whole job:

- **Range edges / navigation:** depth from 0.15 to 10 m (ideal 0.2–5 m) and a 91°×66° depth field of view. That covers walls, sofas and doorways in a typical room, and it is a standard RTAB-Map/Nav2 RGB-D input. Its active IR projector gives depth on plain walls and floors, where passive stereo returns nothing.
- **Toys:** 1080p RGB (86°×55°) for recognition offboard, plus aligned depth.
- **Grasp/place:** a 0.15 m min-Z covers the floor just ahead of a low front camera, with ≤2 % error at 2 m (a few mm at 0.3–0.5 m). That is enough for coarse toy poses. Fine alignment comes from the separate wrist camera, as SENSING.md already plans.
- **Compact/power:** 90×25×30 mm, 98 g, one USB-C cable, <2.5 W average. It already fits the CAD envelope (x±45, y76–106, z73–98), so nothing needs redesigning.

**Upgrade option: Gemini 335 (+$30).** It has the identical 90×25×30 mm body and mounts (¼-20 and 2×M3), so it's a drop-in swap. Buy it instead if early tests show either problem below:
1. Sunlight from patio doors or windows washes out the Gemini 2's projector. The 335's combined active and passive stereo is rated for indoor and outdoor use.
2. Toys right in front of the bumper drop out of depth. At 424×240 the 335 reaches a 0.10 m min-Z.

The 335 is also the newer, actively developed platform (MX6800 ASIC, Orbbec SDK v2). Gemini 2 is a 2023 product and still on sale.

### Why not the tiny Gemini 305?
At 42×42 mm it is the most compact model, but it is a wrist camera. Its passive 18 mm-baseline stereo is only specified to about 1 m and has no projector, so it cannot see room edges or textureless walls. It makes a good **wrist** camera (4 cm min-Z, global shutter, 68 g) if the unselected MOSS wrist-camera slot needs a depth-capable part later. It is not a front-camera replacement.

## Caveats (verify on hardware)
- Prices are US list prices from store.orbbec.com on 2026-11-10. They exclude shipping and tax, and EU/UK resellers differ.
- An active-IR projector can drop out on glossy or black toys and IR-absorbing rugs. Test with the actual toy set.
- Mounting the camera low and forward means close floor objects may fall inside the 0.15 m min-Z or below the 66° vertical FOV. Check the blind zone ahead of the bumper geometrically with the real mount tilt.
- USB3 bandwidth and power on the Pi 5 are shared with the wrist camera (see SENSING.md / POWER.md).

## Sources
- Store prices: https://store.orbbec.com/products/gemini-2 , /gemini-335 , /gemini-336 , /gemini-305 , /gemini-215 , /gemini-335l , /astra-mini-pro
- Gemini 2 specs: https://www.orbbec.com/products/stereo-vision-camera/gemini-2/ and the Gemini 2 Series datasheet v1.7 (Gemini 2: 50 mm baseline, ideal 0.2–5 m; Gemini 2 L: 100 mm, 0.25–7 m)
- Gemini 335 specs: https://www.orbbec.com/products/stereo-vision-camera/gemini-335/ ; Gemini 330 series datasheet (min-Z by resolution)
- Gemini 305: https://www.orbbec.com/gemini-305/ ; passive stereo, no projector: https://openelab.io/blogs/learn/gemini-305-the-ultimate-guide-to-compact-stereo-vision-for-cobots
- Gemini 215/210: https://doc.orbbec.com/documentation/Orbbec%20Gemini%20210%20Series%20Documentation
