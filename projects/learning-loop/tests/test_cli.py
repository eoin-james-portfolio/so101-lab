import json

import pytest

from learning_loop.cli import main


def trials_file(tmp_path):
    path = tmp_path / "trials.jsonl"
    rows = [
        {
            "interrupted": False,
            "success": True,
            "stage": "released in the bin",
            "start_position": "1",
            "policy": "r",
            "checkpoint": "c",
            "control_hz": 30,
        },
        {
            "interrupted": False,
            "success": False,
            "stage": "grasp",
            "start_position": "2",
            "policy": "r",
            "checkpoint": "c",
            "control_hz": 28,
        },
    ]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def test_positions(capsys):
    assert main(["positions"]) == 0
    out = capsys.readouterr().out
    assert "| 20 | 30.0 | 12.0 |" in out


def test_triage_prints_and_writes(tmp_path, capsys):
    out_md = tmp_path / "out.md"
    code = main(
        [
            "triage",
            str(trials_file(tmp_path)),
            "--markdown",
            str(out_md),
            "--manifests",
            str(tmp_path / "m"),
        ]
    )
    assert code == 0
    assert "| r/c | 2 | 1 | 50% | 29.0 |" in capsys.readouterr().out
    assert "| r/c | 2 | 1 | 50% | 29.0 |" in out_md.read_text()


def test_triage_uses_manifest_names(tmp_path, capsys):
    folder = tmp_path / "m"
    main(
        [
            "manifest",
            "new-dataset",
            "dataset_v1",
            "--repo-id",
            "local/x",
            "--episodes",
            "50",
            "--added",
            "baseline",
            "--dir",
            str(folder),
        ]
    )
    main(
        [
            "manifest",
            "new-model",
            "model_v1",
            "--dataset",
            "dataset_v1",
            "--run",
            "r",
            "--checkpoint",
            "c",
            "--steps",
            "100",
            "--dir",
            str(folder),
        ]
    )
    capsys.readouterr()
    main(["triage", str(trials_file(tmp_path)), "--manifests", str(folder)])
    assert "| model_v1 | 2 |" in capsys.readouterr().out


def test_manifest_new_dataset_prints_path(tmp_path, capsys):
    code = main(
        [
            "manifest",
            "new-dataset",
            "dataset_v2",
            "--repo-id",
            "local/x",
            "--episodes",
            "70",
            "--parent",
            "dataset_v1",
            "--added",
            "targeted: stage 2 grasp at positions 3,7",
            "--dir",
            str(tmp_path),
        ]
    )
    assert code == 0
    assert (tmp_path / "dataset_v2.json").is_file()
    assert "dataset_v2.json" in capsys.readouterr().out


def test_manifest_invalid_exits_1(tmp_path, capsys):
    code = main(
        [
            "manifest",
            "new-model",
            "bad",
            "--dataset",
            "dataset_v1",
            "--run",
            "r",
            "--checkpoint",
            "c",
            "--steps",
            "1",
            "--dir",
            str(tmp_path),
        ]
    )
    assert code == 1
    assert "model version" in capsys.readouterr().err


def test_no_command_errors():
    with pytest.raises(SystemExit):
        main([])


def test_bad_trials_line_is_one_line_error(tmp_path, capsys):
    path = tmp_path / "trials.jsonl"
    path.write_text('{"a": \n')
    assert main(["triage", str(path), "--manifests", str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error: ")
    assert "trials.jsonl:1" in err
    assert err.count("\n") == 1
