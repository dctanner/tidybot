# Build guide

A local web app for building TidyBot: every print with a 3D preview and download, the shopping list, and the assembly steps with a 3D view. Prototype build guide.

21 print definitions: 15 custom PETG parts including the IMX335-B holder, and 6 official SO-101 arm parts.

## Run from `hardware/`

```sh
python3 guide/serve.py            # http://127.0.0.1:8770/
```

The server listens on loopback by default; `--port` changes the port and `--host` the address. It needs no internet access: three.js is included in `guide/vendor/`. It serves only the app, the print files, the derived previews and the documents the guide quotes.

## What it shows

| View | Content |
|---|---|
| Overview | Counts, progress, in-app documents, open issues |
| Print | All 21 files with material, colour, orientation and download. Custom parts download as STEP, with a derived STL; official parts download as their original STL. |
| Buy | One order row per item from `BOM.md`. Included kit contents are pre-checked, read-only and searchable. They disappear under “hide what I already have” and do not count toward buying progress or cost. Optional replacements are separate and do not affect required progress. Assembly steps still show whole-build quantities, including supplied hardware. |
| Power & operation | The harness shopping list shares its items and checkboxes with Buy. Open the wiring diagram, bench and battery procedures, print checks and build documents here, or go straight to the 3D harness step. |
| Assemble | 18 steps (G-01 to G-18), each quoting a section of the project documents, with the printed and purchased parts and the leads involved shown in 3D. Bench steps (dry-fit, power harness, power tests, servo setup) show the parts where they will sit in the robot, without the printed body. The power harness, chassis, deck and electronics steps are split into sub-steps, one per document bullet or harness-table row: each highlights the relevant parts. The power harness shows endpoints, not complete routing. See [operation](../docs/OPERATION.md) for bench supply substitution. |

Links such as `#/step/G-14`, `#/print/body_front_panel`, `#/buy`, `#/power`, `#/power/wiring` and `#/power/operation` open a view directly. Keys: arrows move between steps, [ and ] between sub-steps, R replay, Space pause, E explode, G ghost, V reset view, D mark done. Progress is stored in your browser only.

## Limits

- Purchased components use illustrative shapes. Gold marks the wheel locknuts. The four printed PCB clips and adjustable stop are separate prints. Select a part to see what it represents.
- On Buy, count only checked, surplus servo horn screws. The order and estimate subtract these from seven; assembly still shows full installation counts. The optional fit-check downloads include a wheel foot, floor sample and wrist saddle.
- The clips set two 20 mm gaps. The upper USB-C plug envelope overlaps the switch allowance; confirm real clearance and GPIO engagement.
- Leads are tubes along the routes in the harness table of [docs/ELECTRONICS.md](../docs/ELECTRONICS.md). Real leads need slack, and their lengths are estimates.
- The wrist camera mount is shown on its own, not placed on the arm.
- Step animations are illustrative. They are not checked insertion paths.
- Fastener quantities shown on a step are totals for the whole build.

## Regenerate

The following commands require the complete engineering checkout, including separately sourced CAD inputs. They are not needed to run the published guide. `guide/data/guide.json` records the hash of every document and file it uses, so the guide must be regenerated after any change to those documents or to the CAD.

```sh
export PYTHONPATH="$PWD/tools"
.venv-cad/bin/python tools/textcad.py guide generate     # after a document change
.venv-cad/bin/python tools/textcad.py guide verify
systemctl --user restart tidybot-guide.service           # if running as a service
```

After a CAD change, follow [docs/CAD_WORKFLOW.md](../docs/CAD_WORKFLOW.md), which also refreshes the exports the guide displays.

## How it is built

| File | Role |
|---|---|
| `tools/guide_steps.py` | The steps: which document section each quotes, which parts it shows, and which BOM lines it uses |
| `tools/guide_data.py` | Reads `BOM.md` and renders document sections and in-app articles. There is no separate HTML export. |
| `tools/guide_hardware.py` | Draws the purchased parts and leads into `cad/generated/hardware/hardware.glb`, with their positions and sources in `hardware.json` |
| `tools/vendor_meshes.py` | Turns downloaded vendor STEP files into the coloured display meshes kept under `cad/vendor/<part>/` (the STEP files are too large to keep) |
| `tools/guide_export.py` | Writes `guide/data/guide.json` from the part catalogue, the exports, the purchased-part layer and the documents |
| `tools/guide_validate.py` | Checks the guide against its sources |
| `guide/serve.py` | The server |
| `guide/test_guide.py` | Browser test: `.venv/bin/python guide/test_guide.py --shots` (needs Playwright; screenshots go to `.tmp/guide-browser/`) |

The 3D model is `assembly.glb` from the export folder named in `cad/current-consumers.json`, used as exported, plus `cad/generated/hardware/hardware.glb` for the purchased parts and leads. GLB is Y-up in metres; CAD data is Z-up in millimetres: `(x, y, z) CAD → (x, z, −y) / 1000`.

SO-101 parts © TheRobotStudio (Apache-2.0); three.js (MIT). See [NOTICE.md](../NOTICE.md) for credits and the distinction between the public and engineering models.
