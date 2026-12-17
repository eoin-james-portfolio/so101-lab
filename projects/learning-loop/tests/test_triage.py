import json

import pytest

from act_policy.trials import STAGES
from learning_loop import triage
from learning_loop.positions import load_positions, valid_ids

VALID = valid_ids(load_positions())


def row(success, stage, pos, hz=30.0, ckpt="last", policy="run1", **kw):
    return {
        "trial": 1,
        "interrupted": False,
        "success": success,
        "stage": stage,
        "start_position": pos,
        "policy": policy,
        "checkpoint": ckpt,
        "control_hz": hz,
        **kw,
    }


def test_stage_names_match_act_policy():
    assert triage.STAGES == STAGES


def test_read_trials_skips_blank_lines(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_text(json.dumps(row(True, STAGES[5], "1")) + "\n\n")
    assert len(triage.read_trials([path])) == 1


def test_summarise_counts():
    rows = [
        row(True, STAGES[5], "1", hz=30),
        row(False, STAGES[2], "3", hz=20),
        row(False, STAGES[2], "7", hz=25),
        row(False, STAGES[1], "3", hz=25),
        row(None, None, "", interrupted=True),
    ]
    (s,) = triage.summarise(rows, VALID)
    assert s.scored == 4
    assert s.successes == 1
    assert s.rate == 0.25
    assert s.failures_by_stage == {STAGES[2]: 2, STAGES[1]: 1}
    assert s.failures_by_position == {"3": 2, "7": 1}
    assert s.mean_control_hz == 25.0
    assert s.invalid_positions == 0


def test_interrupted_skipped_entirely():
    assert triage.summarise([row(None, None, "", interrupted=True)], VALID) == []


def test_invalid_positions_counted_not_dropped():
    rows = [
        row(False, STAGES[1], ""),
        row(False, STAGES[1], "21"),
        row(True, STAGES[5], "abc"),
        row(False, STAGES[1], "5"),
    ]
    (s,) = triage.summarise(rows, VALID)
    assert s.scored == 4
    assert s.invalid_positions == 3
    assert s.failures_by_position == {"5": 1, "invalid": 2}


def test_groups_by_policy_and_checkpoint():
    rows = [
        row(True, STAGES[5], "1", ckpt="a"),
        row(False, STAGES[0], "1", ckpt="b"),
    ]
    summaries = triage.summarise(rows, VALID)
    assert [s.model for s in summaries] == ["run1/a", "run1/b"]


def test_model_names_override():
    rows = [row(True, STAGES[5], "1", ckpt="a")]
    (s,) = triage.summarise(rows, VALID, names={"run1/a": "model_v1"})
    assert s.model == "model_v1"


def test_missing_control_hz():
    r = row(True, STAGES[5], "1")
    del r["control_hz"]
    (s,) = triage.summarise([r], VALID)
    assert s.mean_control_hz is None


def test_markdown_tables():
    rows = [
        row(True, STAGES[5], "1"),
        row(False, STAGES[2], "3"),
        row(False, STAGES[2], "x"),
    ]
    text = triage.markdown(triage.summarise(rows, VALID))
    assert "| model | trials | successes | success rate | mean control Hz |" in text
    assert "| run1/last | 3 | 1 | 33% | 30.0 |" in text
    assert "Failures by stage" in text
    assert "| run1/last | 0 | 0 | 2 | 0 | 0 | 0 |" in text
    assert "| run1/last | 3 (1), invalid (1) |" in text
    assert "run1/last: 1 trial(s) with a start position that is not 1..20" in text


def test_markdown_no_invalid_note_when_clean():
    text = triage.markdown(triage.summarise([row(True, STAGES[5], "1")], VALID))
    assert "not 1..20" not in text


def test_markdown_empty():
    assert "No scored trials" in triage.markdown([])


def test_model_key_uses_run_folder_from_policy_path():
    r = row(
        True,
        STAGES[5],
        "1",
        policy="/w/outputs/train/RUN/checkpoints/020000/pretrained_model",
        ckpt="020000",
    )
    assert triage.model_key(r) == "RUN/020000"


def test_unknown_failure_stage_is_noted_not_lost():
    rows = [
        {"success": False, "stage": 2, "start_position": "1", "policy": "p"},
        {"success": False, "stage": "grasp", "start_position": "1", "policy": "p"},
    ]
    summaries = triage.summarise(rows, set(range(1, 21)))
    text = triage.markdown(summaries)
    assert summaries[0].failures_by_stage == {"2": 1, "grasp": 1}
    assert "1 failed trial(s) with a stage that is not one of" in text


def test_read_trials_truncated_line_has_location(tmp_path):
    path = tmp_path / "trials.jsonl"
    path.write_text('{"a": 1}\n{"a": \n')
    with pytest.raises(ValueError, match=r"trials.jsonl:2"):
        triage.read_trials([path])


def test_read_trials_non_object_line_has_location(tmp_path):
    path = tmp_path / "trials.jsonl"
    path.write_text('{"a": 1}\n[1]\n')
    with pytest.raises(ValueError, match=r"trials.jsonl:2.*object"):
        triage.read_trials([path])
