# CAD files

Prototype, revision `tidybot-r1`. Not a print or assembly approval; see [status](../docs/STATUS.md), [printing](../PRINTING.md) and the [workflow](../docs/CAD_WORKFLOW.md).

| Path | Contents |
|---|---|
| `step/*.step` | The 12 custom parts including `wrist_camera_mount`, one per file, in print orientation on a 180 mm bed. **Print these.** |
| `step/so101/*.step` | CAD copies of the six official SO-101 arm parts, used for assembly checks. Do not print these. |
| `print/so101/*.stl` | The six official SO-101 arm print files, unmodified. **Print these.** |
| `bambu/` | Importable Bambu Studio JSON process and filament settings for the A1 mini (`0.4 mm` nozzle), including PETG and PLA options for every custom part. |
| `generated/step-manifest.json` | Index of every STEP file: hash, bed placement, material, source hashes. |
| `generated/print-check/` | print-check results per custom part. |
| `generated/validation/` | Assembly check results. |
| `generated/current-model/` | Catalogue, frames and derived exports for the build guide and mechanism checks. |
| `current-consumers.json` | Selected export folders for the build guide and mechanism checks. |
| `wrist-camera-selection.json` | Waveshare IMX335-B selection, drawing hash and holder interface. |
| `vendor/so101/` | Unmodified files from TheRobotStudio/SO-ARM100 (Apache-2.0), with provenance. |
| `vendor/waveshare/ddsm210/` | Dated DDSM210 STEP and drawing, the drive geometry for clearance and mechanism checks. |
| `vendor/waveshare-ddsm-driver-hat-a/` | Populated upper HAT and provenance for the three board assemblies. |
| `vendor/et-s231/` | Reference documents only; not the selected camera or holder. |

The geometry is written in `tools/cad_*.py`. Nothing under `generated/` or `step/` is edited by hand.
