import json
from dataclasses import replace
from typing import Any

import pytest

from learning_loop.manifest import (
    DatasetVersion,
    ModelVersion,
    default_dir,
    model_names,
    read_dataset,
    read_model,
    write_manifest,
)

BASE_DATASET = DatasetVersion(
    version="dataset_v1",
    repo_id="local/loop_v1",
    root=None,
    episodes=50,
    parent=None,
    added="baseline demos",
)
BASE_MODEL = ModelVersion(
    version="model_v1",
    dataset="dataset_v1",
    run="act_v1",
    checkpoint="020000",
    steps=20000,
    parent=None,
)


def dataset(**kw: Any) -> DatasetVersion:
    return replace(BASE_DATASET, **kw)


def model(**kw: Any) -> ModelVersion:
    return replace(BASE_MODEL, **kw)


def test_default_dir():
    assert default_dir().parts[-3:] == ("outputs", "loop", "manifests")


def test_dataset_round_trip(tmp_path):
    path = write_manifest(dataset(), tmp_path)
    assert path == tmp_path / "dataset_v1.json"
    assert read_dataset(path) == dataset()


def test_model_round_trip(tmp_path):
    path = write_manifest(model(parent="model_v0"), tmp_path)
    assert read_model(path) == model(parent="model_v0")
    assert json.loads(path.read_text())["kind"] == "model"


def test_dataset_child(tmp_path):
    child = dataset(
        version="dataset_v2",
        parent="dataset_v1",
        episodes=70,
        added="targeted: stage 2 grasp at positions 3,7",
    )
    assert read_dataset(write_manifest(child, tmp_path)) == child


@pytest.mark.parametrize(
    "bad",
    [
        dict(version="v1"),
        dict(version="model_v1"),
        dict(episodes=0),
        dict(repo_id="", root=None),
        dict(parent="dataset_v1"),
        dict(added=""),
    ],
)
def test_dataset_invalid(bad, tmp_path):
    with pytest.raises(ValueError):
        write_manifest(dataset(**bad), tmp_path)


@pytest.mark.parametrize(
    "bad",
    [
        dict(version="dataset_v1"),
        dict(dataset="x"),
        dict(steps=0),
        dict(checkpoint=""),
        dict(run=""),
        dict(parent="model_v1"),
    ],
)
def test_model_invalid(bad, tmp_path):
    with pytest.raises(ValueError):
        write_manifest(model(**bad), tmp_path)


def test_no_overwrite(tmp_path):
    write_manifest(dataset(), tmp_path)
    with pytest.raises(FileExistsError):
        write_manifest(dataset(), tmp_path)


def test_read_wrong_kind(tmp_path):
    path = write_manifest(model(), tmp_path)
    with pytest.raises(ValueError, match="dataset"):
        read_dataset(path)


def test_read_bad_fields(tmp_path):
    path = tmp_path / "dataset_v1.json"
    path.write_text(json.dumps({"kind": "dataset", "version": "dataset_v1"}))
    with pytest.raises(ValueError):
        read_dataset(path)


def test_model_names(tmp_path):
    write_manifest(model(), tmp_path)
    write_manifest(dataset(), tmp_path)
    write_manifest(
        model(version="model_v2", run="act_v2", checkpoint="last", parent="model_v1"),
        tmp_path,
    )
    assert model_names(tmp_path) == {
        "act_v1/020000": "model_v1",
        "act_v2/last": "model_v2",
    }


def test_model_names_missing_folder(tmp_path):
    assert model_names(tmp_path / "none") == {}
