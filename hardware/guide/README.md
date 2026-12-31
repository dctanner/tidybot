# TidyBot build guide · sloped-shell branch

This branch serves the [UPS-cowl study](../design/explorations/ups-cowl/README.md), not the level chassis. **Unpowered review only.** The Waveshare acrylic insulation is unresolved, the wrist bracket is on hold, and nothing has been physically qualified.

Check the [31.6 × 24.6 mm shoulder pocket](http://127.0.0.1:8770/#/step/G-11/seat) with the unpowered servo. It has nominal interference of 0.10 mm per wall. The 5 mm wheel feet leave the M3 × 12 screws nominally flush; verify full nylon engagement. Looking at the front, the PCB stack is 4 mm farther left; the camera stays centred on two 4 mm wide saddles. Route each wheel lead over the [square brace beside the rear foot](http://127.0.0.1:8770/#/step/G-10/wall). Use a [5.5 mm socket on the exposed nuts](http://127.0.0.1:8770/#/step/G-10/socket) before fitting the UPS. Four **15 mm** male–female upper posts carry the inverted DDSM HAT. Keep the four lower Pi posts at **20 mm**. The stack illustration, purchase schedule and G-11 include this distinction.

The UPS 5 V output feeds Pi USB-C. The Pi has a separate USB cable to each driver. Both GPIO headers stay unmated. This is the physical connection layout, not a power release.

Use the **Gemini 335 V2.0 without front rubber feet**. The guide illustrates a camera envelope; the [V2.0 fit report](../design/explorations/ups-cowl/cad/generated/orbbec-fit.json) binds the original Orbbec STEP to both camera prints. Regenerate the report after a study STEP export. The [engineering instructions](../design/explorations/ups-cowl/README.md) explain how to build a private review assembly with the actual camera.

The chassis has two short [rear receivers](http://127.0.0.1:8770/#/step/G-14/rear-clips) behind the wheels and two [side receivers](http://127.0.0.1:8770/#/step/G-14/side-clips) near the front. The four shell hooks are unchanged. The [four camera surround clips](http://127.0.0.1:8770/#/step/G-15/clips) are separate. Use a matching `camera_house` and `camera_base`; dry-fit the pair before installing the Gemini.

## Run locally

From `hardware/`, run `python3 guide/serve.py` and open http://127.0.0.1:8770/. Python 3 and a WebGL 2 browser are enough. The server listens on loopback by default. It verifies the source hashes before starting and serves only selected files and bound derivatives. No private vendor STEP download is required.

## What to review

- **Print:** 19 definitions: eight PETG parts including the wrist reference, four SO-101 links and seven ElRobot PLA parts. The study replaces the chassis and one-piece shell, adds the finned camera base, clip-on surround and UPS adapter, and drops the separate rear panel. Use the matching twin-wall chassis and flat UPS adapter together. The forward wall joins the tower and the rear wall spans both guard posts. Fit the UPS base to the adapter, drive the horizontal screw across the empty bays, fasten the rear ears, then check the inert cells and cover.
- **Buy:** required and optional items, included hardware and separate UK/US estimates and payments. Unpriced items are excluded from the subtotal. Seven K30 screws cover the caster (3), Gemini tower anchor (1), UPS tower anchor (1) and rear guard posts (2).
- **Power & operation:** inert gauges and mechanical clearance only. See the [isolation hold](../design/explorations/ups-cowl/guide/Power.md) before handling parts. This is not a wiring or commissioning procedure.
- **Assemble:** 18 steps. Inspect the [wheel guards](http://127.0.0.1:8770/#/step/G-10/wall), [horizontal Gemini anchor](http://127.0.0.1:8770/#/step/G-11/tower-anchor), [UPS tower screw](http://127.0.0.1:8770/#/step/G-13/anchor), [two rear posts](http://127.0.0.1:8770/#/step/G-13/posts), [clip-on surround](http://127.0.0.1:8770/#/step/G-15), [shell off](http://127.0.0.1:8770/#/step/G-18/shell-off) or [backplate](http://127.0.0.1:8770/#/step/G-18/backplate). Inspect the [rear holes](http://127.0.0.1:8770/#/step/G-14/ports) and [included controls](http://127.0.0.1:8770/#/step/G-14/controls). Keep both fittings clear during shell installation and removal. Verify access to the nuts and leads on a physical sample. Motion is illustrative; the wrist reference is never shown installed.

Drag to orbit, right-drag to pan, wheel to zoom. Arrows change steps, brackets change sub-steps. R replays, Space pauses, E explodes, G ghosts, V resets the view and D marks progress. Progress is browser-local. Changes to the mount revision reset affected parts and steps, not payments.

## Regeneration

From the engineering checkout in `hardware/`, first regenerate the study exports and checks as described in its README. Keep the original catalogue and current-consumer receipts for the wrist reference, SO-101 links and ElRobot hand. The study supplies both wheel mounts. Do not select the study as a simulation export.

```sh
export PYTHONPATH="$PWD/tools"
.venv-cad/bin/python tools/textcad.py guide generate
.venv-cad/bin/python tools/textcad.py guide verify
.venv/bin/python guide/test_guide.py --shots    # Playwright + Chromium
systemctl --user restart tidybot-guide.service # only when installed
```

`tools/guide_study.py` verifies the study STEP manifest and all 13-rule reports, tessellates the seven bed-oriented parts and assembles the display GLBs using the study placements. The other prints retain their selected downloads. The separate hardware layer uses illustrative shapes and connector endpoints only. `guide/data/ups-cowl/receipt.json` binds these derivatives. `tools/guide_export.py` generates `guide/data/guide.json` from those receipts, the [study guide sources](../design/explorations/ups-cowl/guide/Assembly.md), shared price rows and `tools/guide_steps.py`. `tools/guide_validate.py` verifies the generation, print inventory, 3D leaves, world bounds and documents. All guide files needed at runtime are tracked.

SO-101 © TheRobotStudio and ElRobot by NormaCore (Apache-2.0); three.js (MIT). See [NOTICE.md](../NOTICE.md).
