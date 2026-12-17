# learning-loop

The loop around an ACT policy on the follower: run it on fixed start
positions, log every trial, group the failures, record demos that target the
worst one, retrain, and test again on the same positions. The point is the
ML loop (data, versions, evaluation), not the robotics.

## Goal

At least two rounds done, each with a model version, the dataset it was
trained on, and its score on the same 20 start positions. A results table
shows success rate and failure breakdown per round, so every change in the
number can be traced to what changed in the data.

## The loop

| Step | Uses | Produces |
|---|---|---|
| Record demos | `so101-record` | dataset version |
| Train | `so101-train` | model version |
| Evaluate on the 20 positions | `so101-eval` (`trials.jsonl`: success, stage, start position, control rate) | one row per trial |
| Triage | this project | failures by stage and position, per model version |
| Targeted demos | `so101-record`, at the worst positions or stage | next dataset version |

This project adds what the tools above do not have: the 20 fixed positions,
a manifest per dataset and model version (what went in, what it was trained
from), and the triage report and results table built from `trials.jsonl`.

## Expected results

Written before the first run.

- Baseline (v0, ACT on about 50 demos, trained on the Mac): 30-80% success
  on the 20 positions. Below 30% means look at the data and the control rate
  before building more of the loop.
- Each round: the failure stage that was targeted drops in count, and the
  overall success rate rises by at least 3 trials out of 20 (15 points).
  A smaller change is within trial-to-trial noise on 20 trials and counts as
  no improvement.
- Control rate on the Mac: 25 Hz or more. Under 25 Hz, the eval numbers are
  reported with the rate next to them.

## Status (2026-12-17)

- Done: project created; the 20 fixed positions (`configs/positions.yaml`,
  numbers are a first guess until marked on the table); dataset and model
  version manifests; triage report and results table; the `so101-loop` CLI.
- Doing: nothing yet.
- Next: record the baseline demos, train v0, first eval.

## Layout

- `src/learning_loop/`: the code.
- `tests/`: tests for it.
- `configs/`: run configs for this project. Machine settings (ports, cameras)
  stay in the root `configs/`.

## Use

```bash
uv run so101-loop positions                      # the 20 start positions
uv run so101-loop manifest new-dataset dataset_v1 --repo-id local/<name> \
    --episodes 50 --added "baseline demos"
uv run so101-loop manifest new-model model_v1 --dataset dataset_v1 \
    --run <training run folder> --checkpoint 020000 --steps 20000
uv run so101-loop triage outputs/eval/<run>/<checkpoint>/trials.jsonl \
    --markdown outputs/loop/round1.md            # results + failure tables
```

Manifests are JSON in `outputs/loop/manifests/` (`--dir` to change), one per
version; a version is never overwritten. `triage` names each row by the model
version whose manifest has the same run and checkpoint, else `<run>/<checkpoint>`.
Interrupted trials are skipped; a start position outside 1..20 is counted and
reported, not dropped.

## Run

```bash
uv sync --dev --all-packages
uv run pytest projects/learning-loop
```
