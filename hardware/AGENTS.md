<!-- print-check:start -->
## Print-check skill (default for CAD/printing work)

Before creating, changing, exporting, or reviewing printable geometry, read
`.pi/skills/print-check/SKILL.md` and follow it. Run the checker after geometry
changes when STEP/BREP or build123d solids are available. STL/mesh inputs are
unsupported: report the format blocker rather than claiming a check passed.
Do not replace existing project validation or regenerate unrelated artifacts.
<!-- print-check:end -->

## CAD source of truth and design-change workflow

Read `docs/CAD_WORKFLOW.md` before design work. Printable CAD is written in
`tools/cad_*.py` (dimensions in `tools/params.py`, placements in
`tools/datums.py`). Exports are `cad/step/*.step` and `cad/step/so101/*.step`,
indexed by `cad/generated/step-manifest.json`. Vendor originals are under
`cad/vendor/` and are never edited.

Workflow: read the skill → edit the CAD → apply the skill to each affected
bed-oriented solid → `tools/release_step.py --parts ...` → `tools/check_step.py`
on the exported STEP → `tools/validate_*.py` and `tests/` → refresh the preview,
guide → update the documents → slicer review and physical tests.
Report failures and limitations as they are.

Do not hand-edit generated STEP files, manifests or results, and do not convert
triangles to BREP. The repository describes one design, `tidybot-r1`: when the
design changes, update the documents to describe the new design rather than
adding history. Nothing has been printed or tested; never write that a part is
verified, approved or print-ready without physical evidence.
