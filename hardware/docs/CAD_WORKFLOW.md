# CAD workflow

Read the [print-check skill](../.pi/skills/print-check/SKILL.md) before changing geometry. Current results are in [STATUS.md](STATUS.md).

**Public checkout:** use the included exports for Studio, the Build Guide and print downloads. Purchased components in the public viewer are illustrative, not fit gauges. Regenerating the engineering model, including the full guide and vendor-dependent tests below, requires the separate `cad/vendor/` collection. See [attribution and scope](../NOTICE.md). The published validation reports describe the original engineering inputs, not the simplified visuals.

## Where things are

| What | Where |
|---|---|
| Dimensions | `tools/params.py` |
| Arm placement, kinematics, fixed interface positions | `tools/datums.py` |
| Part geometry | `tools/cad_*.py`: `cad_shell` (level shell), `cad_front_panel` (rear cover), `cad_hatch` (floor pack, connectors and cradle), `cad_locks` (floor snaps), `cad_custom` (chassis and caster seats), `cad_shoulder` (tower), `cad_wheels` and `cad_wheel_braces` (removable mounts and bearing walls), `cad_stack` (hollow posts and camera holder), `cad_gemini`, `cad_pi5`, `cad_hat_mount` and `cad_ddsm_hat` (camera, boards, hardware and cable allowances) |
| Exported print files | `cad/step/*.step` (custom), `cad/step/so101/*.step` (CAD copies of the official arm parts, for assembly checks only) |
| Manifest | `cad/generated/step-manifest.json`: every STEP file, its hash, bed placement and source hashes |
| Official print files | `cad/print/so101/*.stl`, unmodified |
| Hand | `cad/sources/normacore/`, `tools/cad_elrobot.py`, `cad/step/elrobot/*.step` (seven PLA prints), `tests/test_elrobot.py` (opening, gear clearance, roll stops) |
| Wrist camera | `cad/wrist-camera-selection.json` (Waveshare outline and part number), `tools/cad_wrist.py` (holder in the ElRobot idler frame), `tests/test_wrist.py` (fit gauges) |
| Vendor originals | `cad/vendor/` (SO-101, DDSM210, Pi, both HATs and reference documents). Never edit these. Display meshes of other purchased parts sit beside them, made by `tools/vendor_meshes.py`, each with a `provenance.json`. |
| Purchased parts and leads in the guide | `tools/guide_hardware.py` → `cad/generated/hardware/` (display only, not a fit check) |
| Check results | `cad/generated/print-check/`, `cad/generated/validation/`, `docs/PRINT_CHECK_FINDINGS.md` |
| Guide and mechanism inputs | `cad/generated/current-model/` |

Do not hand-edit STEP files, the manifest or generated results. Do not turn a mesh into a solid to get it through a check.

## Environments

Three Python environments, each for one job. Do not install into them casually.

| Environment | Used for |
|---|---|
| `.venv-cad` (Python 3.12, build123d; `tools/requirements-cad.txt`) | CAD, export, checks, validators, tests |
| `.venv-texttocad` (Python 3.14; `requirements-texttocad.lock`) | STL, GLB and mechanism exports, run through `tools/text_to_cad_env.sh` |

`.venv` (playwright) is only needed for the guide's browser test. The print-check command is found on `PATH` or under `~/.local/share/uv/tools/print-check-toolkit/`.

## Changing a part

Run from `hardware/` with `export PYTHONPATH="$PWD/tools"`.

1. Edit the geometry in `tools/cad_*.py`. Check the changed solid with print-check in its print orientation before exporting.
2. Export the parts you changed. Every other part must still match its file, or the export stops:
   ```sh
   .venv-cad/bin/python tools/release_step.py --parts body_shell chassis
   ```
3. Check the exported files and regenerate the findings:
   ```sh
   .venv-cad/bin/python tools/check_step.py
   ```
4. Run the assembly checks and tests:
   ```sh
   for v in step front_panel rear_controls hatch liners wheels gemini pi5; do .venv-cad/bin/python tools/validate_$v.py; done
   .venv-cad/bin/python -m unittest discover -s tests
   ```
   `validate_gemini.py` and `validate_pi5.py` currently exit 1 for the known open issues in [STATUS.md](STATUS.md).
5. Refresh the preview sheet, guide and CAD exports (`NEW-TAG` must be a new name):
   ```sh
   .venv-cad/bin/python tools/render_preview.py
   .venv-cad/bin/python tools/textcad.py frames
   .venv-cad/bin/python tools/textcad.py catalogue
   .venv-cad/bin/python tools/textcad_pipeline.py generate --refresh NEW-TAG
   systemctl --user restart tidybot-guide.service
   ```
   The pipeline also redraws the guide's purchased parts and leads (`tools/guide_hardware.py`); run that script on its own after changing a harness route or a purchased-part position. Then delete the previous export folders under `cad/generated/current-model/exports/`.
6. Update the documents, then slice and test-print.

Report failures as they are. Do not loosen a threshold or accept a finding to make a check pass.
