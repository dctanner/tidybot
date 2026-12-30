# Attribution and licences

## Original TidyBot work

Copyright © 2026 Damien Tanner. The following grants apply to original work only:

| Material | Licence |
|---|---|
| Software, including the Python CAD generators, simulator, Studio and Build Guide code | [MIT](../LICENSE) |
| Hardware designs, including original CAD, drawings, print files and their design sources | [CERN Open Hardware Licence, permissive variant 2.0](../LICENSES/CERN-OHL-P-2.0.txt) |
| Documentation, articles and original illustrations | [Creative Commons Attribution 4.0](../LICENSES/CC-BY-4.0.txt) |

You may use the CAD programs under MIT. The hardware designs they describe and produce are also available under CERN-OHL-P-2.0. Credit **Damien Tanner, TidyBot**, identify changes and retain the relevant notices. This unbuilt prototype comes without a warranty. See [hardware status](docs/STATUS.md) before using the design.

## Third-party material

These components retain their own terms, including where included in a combined model. The project licences do not replace them.

- **SO-101 arm — [Apache-2.0](../LICENSES/Apache-2.0.txt).** Source: [TheRobotStudio/SO-ARM100 at a758567](https://github.com/TheRobotStudio/SO-ARM100/tree/a758567c3978dfeefe282ede0500085a48fe8f78). `cad/print/so101/` contains four unmodified arm STLs. The corresponding `cad/step/so101/` files are reoriented exports. Arm meshes in `cad/generated/current-model/exports/` are tessellated, positioned or combined for display and simulation.
- **ElRobot parallel gripper — [Apache-2.0](cad/sources/normacore/LICENSE).** [NormaCore / @norma_core_dev, pgripper at 78dd9f3](https://github.com/norma-core/norma-core/tree/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/hardware/pgripper). Original STEP and manual in `cad/sources/normacore/`. TidyBot modifications: selection and reorientation, diagonal print lands on the base and jaws, relieved pinion teeth and terminal rack flanks, indexed wrist, tessellation, placement and motion in the guide and simulation. The wrist holder uses the square_34mm idler foot from the assembly, a folded spine and the TidyBot Waveshare seat. See `tools/cad_elrobot.py` and `tools/cad_wrist.py`.
- **three.js r170 — [MIT](guide/vendor/LICENSE-three.txt).** © 2010–2024 three.js authors. The local runtime and add-ons in `guide/vendor/` support both offline viewers. Add-on imports have been adjusted for local loading.
- **Print-check skill — [FSL-1.1-MIT](../LICENSES/FSL-1.1-MIT.txt).** Copyright 2026 Ordinary Systems LLC. The [skill](.pi/skills/print-check/SKILL.md) describes checks from [Nurb](https://github.com/Shpigford/nurb/tree/39452e686f6b3825de836f69b9752a0a262ab555). Its current terms are not the project MIT licence.

## Purchased components and source documents

The public snapshot omits the `cad/vendor/` reference collection, manufacturer documents and copied text, the detailed purchased-part display layer, and film production assets. It uses simple display shapes for purchased hardware and simplified wheel visuals in the simulator. These are not models for manufacturing, fit checks or validation. The checked-in print files, simulator and guide can be used without the reference collection. Rebuilding the complete engineering model and repeating vendor-dependent checks require separately obtained source files.

Product names and trademarks belong to their owners. See the [BOM](BOM.md) for product links and [power sources](research/pi5-power/sources.json) for citations. No endorsement is implied.
