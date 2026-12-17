# Projects

One folder per project. Each one is its own uv workspace package and can
depend on the shared `so101` package.

```
projects/<name>/
├── pyproject.toml   # depends on so101 through the workspace
├── README.md        # Goal, Expected results, Status
├── src/<name>/      # code
├── tests/           # tests
└── configs/         # run configs for this project
```

## Adding a project

```bash
uv run python scripts/new-project.py <name> "<one-line description>"
uv sync --dev --all-packages
uv run pytest projects/<name>
```

The script copies `_template`, renames the package, adds the project to the
coverage sources in the root `pyproject.toml` and to the table below. Fill in
Goal and Expected results in the new README before writing code. Commit the
updated `uv.lock`, and add an entry to `docs/progress.md`.

Third-party dependencies (LeRobot, torch, and so on) go in the project's own
`pyproject.toml`, added with `uv add --package <name> <dependency>`.

## Projects

| Project | Goal | Status |
|---|---|---|
| [act-policy](act-policy/) | Train and run an ACT policy on the follower | `so101-train` and `so101-eval` built; 1,000-step smoke run on the M4 next |
| [hw-setup](hw-setup/) | LeRobot installed in the workspace and the arm tools run from it | In use |
| [learning-loop](learning-loop/) | Log, triage and retrain an ACT policy on the follower, round by round | Started |
