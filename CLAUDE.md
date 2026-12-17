# so101-lab

A uv workspace for SO-101 arm projects (LeRobot, Feetech STS3215 servos, leader + follower arms).
Goal: an ML learning loop. The arm runs a trained ACT policy, failures are logged and triaged, targeted demos are recorded, and the model is retrained and re-evaluated on a fixed set of start positions. Focus is ML engineering, not robotics.

## Run
- Set up: `uv sync --dev --all-packages`
- Test: `uv run pytest` (`--cov` for line and branch coverage per module)
- Lint and types: `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check`
- New project: `uv run python scripts/new-project.py <name> "<description>"`

## Layout
- `shared/so101/`: package `so101`, code used by more than one project.
- `projects/<name>/`: one workspace package per project (`src/`, `tests/`, `configs/`, `README.md`). `projects/_template/` is excluded from the workspace, ty and pytest.
- `hardware/`: calibration JSON, URDF, CAD, `bom.md`.
- `configs/`: machine config. `local.yaml` is gitignored.
- `scripts/`: thin wrappers around LeRobot CLIs, and `new-project.py`.
- `docs/`: `progress.md` (newest first), `setup.md`, `decisions.md`, `working-rules.md`.

## Rules
- Tests first for anything under `src/`.
- Code needed by one project stays there; move it to `shared/so101/` only when a second project needs it.
- Hardware files go under `hardware/`, never in `src/`. Outputs, recordings and datasets never go in the repo.
- Commands that move the arm or spend money ask first (patterns in `.claude/settings.json`; a new arm-moving command needs adding there).
- More file-placement and dependency rules: `docs/working-rules.md`.

## Done means
- `pytest`, `ruff check`, `ruff format --check` and `ty check` pass.
- `docs/progress.md` has an entry for the finished task.
