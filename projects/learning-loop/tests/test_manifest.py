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
        model(version="model_v2", run="act_v2", checkpoint="030000", parent="model_v1"),
        tmp_path,
    )
    assert model_names(tmp_path) == {
        "act_v1/020000": "model_v1",
        "act_v2/030000": "model_v2",
    }


def test_model_names_missing_folder(tmp_path):
    assert model_names(tmp_path / "none") == {}


def test_same_key_collision_names_both_versions(tmp_path):
    write_manifest(BASE_MODEL, tmp_path)
    write_manifest(replace(BASE_MODEL, version="model_v10"), tmp_path)
    with pytest.raises(ValueError, match=r"model_v1.*model_v10.*act_v1/020000"):
        model_names(tmp_path)


def test_checkpoint_last_rejected(tmp_path):
    with pytest.raises(ValueError, match="020000"):
        write_manifest(replace(BASE_MODEL, checkpoint="last"), tmp_path)


@pytest.mark.parametrize("field", ["run", "checkpoint"])
@pytest.mark.parametrize("bad", ["a b", "a/b", "é"])
def test_unsafe_characters_rejected(tmp_path, field, bad):
    with pytest.raises(ValueError, match=field):
        write_manifest(replace(BASE_MODEL, **{field: bad}), tmp_path)


@pytest.mark.parametrize(
    "content",
    ["[1, 2]", '"text"', "not json"],
)
def test_read_rejects_non_object(tmp_path, content):
    path = tmp_path / "model_v1.json"
    path.write_text(content)
    with pytest.raises(ValueError, match="model_v1.json"):
        read_model(path)


def test_read_rejects_wrong_field_type(tmp_path):
    path = write_manifest(BASE_MODEL, tmp_path)
    data = json.loads(path.read_text())
    data["steps"] = "20000"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=r"model_v1.json.*steps"):
        read_model(path)
