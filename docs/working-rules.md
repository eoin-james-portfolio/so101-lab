# Working rules

Detail behind the short rules in `CLAUDE.md`.

## Where new files go

- Projects depend on `so101` through the workspace:
  `[tool.uv.sources] so101 = { workspace = true }`.
- CAD binaries go through Git LFS.
- Project run configs go in `projects/<name>/configs/`; machine settings in
  the root `configs/`.
- Outputs, recordings and datasets stay out of the repo (`outputs/`, `/data`
  and `*.mp4` are ignored).
- Third-party dependencies go in the project that needs them:
  `uv add --package <name> <dep>`.

## New projects

Run `uv run python scripts/new-project.py <name> "<description>"`. It starts
from `projects/_template/`.
