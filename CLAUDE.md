# so101-lab

A uv workspace for SO-101 arm projects (LeRobot, Feetech STS3215 servos, leader + follower arms). Public repo.

## Run
- Set up: `uv sync --dev --all-packages`
- Test: `uv run pytest` (`uv run pytest --cov` for line and branch coverage)
- Lint and types: `uv run ruff check . && uv run ruff format --check . && uv run ty check`
- Arm start-up: the `so101-arm-init` skill; full runbook in `docs/setup.md`

## Layout
- `shared/so101/`: package `so101`, code used by 2+ projects. Code for one project stays in that project.
- `projects/<name>/`: one workspace package each (`src/`, `tests/`, `configs/`, `README.md`); copy `projects/_template/` (excluded from workspace, ty, pytest)
- `hardware/`: calibration JSON, URDF, CAD, `bom.md`; never in `src/`. CAD binaries go through Git LFS.
- `configs/`: machine config; `local.yaml` is gitignored. `scripts/`: thin wrappers around LeRobot CLIs.
- `docs/`: `progress.md` (newest first), `setup.md`, `decisions.md`

## Rules
- Hardware safety: the leader is always 5 V. Never plug the 12 V supply into the leader's board; label both supplies and read the servo label first (`hardware/bom.md#servo-voltage-and-power-supply`). Power off if anything buzzes, stalls or gets hot.
- Ask before any command that moves the servos (`so101-calibrate`, `so101-setup-motors`, `so101-teleop`, `so101-record`, `so101-eval`, `so101-align --watch`, any `lerobot-*`); `.claude/settings.json` enforces this with `ask` rules.
- Anything that moves the arms needs the owner at the arms. Agents run only read-only checks (port listing, `--dry-run`) alone. Record into a new dataset; never `--resume` an old one.
- Outputs, recordings and datasets never go in the repo (`outputs/`, `/data`, `*.mp4` ignored).
- Dependencies go in the project that needs them: `uv add --package <name> <dep>`; projects use `so101` via `[tool.uv.sources] so101 = { workspace = true }`.
- Tests first for anything under `src/`.

## Done means
- The three checks above pass and CI is green.
- An entry is added to `docs/progress.md` for each finished task.
- Anything not run on real hardware is labelled untested (see "What has not been tested on hardware" in `docs/setup.md`).
