"""Version manifests: what went into each dataset and model version.

One small JSON file per version, ``dataset_vN.json`` or ``model_vN.json``,
under ``outputs/loop/manifests/`` by default (``outputs/`` is gitignored).
"""

import json
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

MANIFEST_DIR = Path("outputs") / "loop" / "manifests"
_WORKSPACE = Path(__file__).resolve().parents[4]
_DATASET = re.compile(r"dataset_v\d+")
_MODEL = re.compile(r"model_v\d+")
# Same characters triage keeps in run names (act_policy.policy_check.run_name).
_SAFE = re.compile(r"[A-Za-z0-9_.\-]+")


@dataclass(frozen=True)
class DatasetVersion:
    version: str  # dataset_vN
    repo_id: str  # LeRobot repo id; may be empty if root is given
    root: str | None  # local dataset folder, if not under the default home
    episodes: int
    parent: str | None  # the dataset version this one extends, None for the first
    added: str  # what was added and why


@dataclass(frozen=True)
class ModelVersion:
    version: str  # model_vN
    dataset: str  # dataset_vN it was trained on
    run: str  # training run folder name
    checkpoint: str
    steps: int
    parent: str | None  # model_vN it was resumed or compared from, None for v0


def default_dir() -> Path:
    return _WORKSPACE / MANIFEST_DIR


def _check_parent(parent: str | None, pattern: re.Pattern[str], version: str) -> None:
    if parent is None:
        return
    if not pattern.fullmatch(parent):
        raise ValueError(f"parent {parent!r} is not a {pattern.pattern} version")
    if parent == version:
        raise ValueError("a version cannot be its own parent")


def validate(m: DatasetVersion | ModelVersion) -> None:
    if isinstance(m, DatasetVersion):
        if not _DATASET.fullmatch(m.version):
            raise ValueError(
                f"dataset version must look like dataset_v1: {m.version!r}"
            )
        if not (m.repo_id or m.root):
            raise ValueError("a dataset needs a repo_id or a root")
        if m.episodes < 1:
            raise ValueError("episodes must be at least 1")
        if not m.added.strip():
            raise ValueError("say what was added and why")
        _check_parent(m.parent, _DATASET, m.version)
    else:
        if not _MODEL.fullmatch(m.version):
            raise ValueError(f"model version must look like model_v1: {m.version!r}")
        if not _DATASET.fullmatch(m.dataset):
            raise ValueError(f"dataset must look like dataset_v1: {m.dataset!r}")
        if not m.run or not m.checkpoint:
            raise ValueError("a model needs a run folder and a checkpoint")
        for name, value in (("run", m.run), ("checkpoint", m.checkpoint)):
            if not _SAFE.fullmatch(value):
                raise ValueError(
                    f"{name} {value!r} may only use letters, digits, _, . and -"
                )
        if m.checkpoint == "last":
            raise ValueError(
                "checkpoint 'last' moves when training resumes; record the "
                "numbered step checkpoint instead, e.g. 020000"
            )
        if m.steps < 1:
            raise ValueError("steps must be at least 1")
        _check_parent(m.parent, _MODEL, m.version)


def write_manifest(
    m: DatasetVersion | ModelVersion, folder: Path | None = None
) -> Path:
    """Validate and write ``<version>.json``; never overwrites a version."""
    validate(m)
    folder = default_dir() if folder is None else folder
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{m.version}.json"
    kind = "dataset" if isinstance(m, DatasetVersion) else "model"
    with path.open("x") as f:
        f.write(json.dumps({"kind": kind, **asdict(m)}, indent=2) + "\n")
    return path


def _read(path: Path, kind: str, cls: type[Any]) -> Any:
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: not valid JSON ({e})") from e
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    if data.get("kind") != kind:
        raise ValueError(f"{path}: not a {kind} manifest")
    names = {f.name for f in fields(cls)}
    missing = names - data.keys()
    if missing:
        raise ValueError(f"{path}: missing {sorted(missing)}")
    for f in fields(cls):
        value = data[f.name]
        if f.name in ("episodes", "steps"):
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif f.name in ("parent", "root"):
            ok = value is None or isinstance(value, str)
        else:
            ok = isinstance(value, str)
        if not ok:
            raise ValueError(f"{path}: wrong type for {f.name!r}: {value!r}")
    m = cls(**{k: data[k] for k in names})
    validate(m)
    return m


def read_dataset(path: Path) -> DatasetVersion:
    return _read(path, "dataset", DatasetVersion)


def read_model(path: Path) -> ModelVersion:
    return _read(path, "model", ModelVersion)


def model_names(folder: Path | None = None) -> dict[str, str]:
    """``<run>/<checkpoint>`` -> model version, for triage to name its rows."""
    folder = default_dir() if folder is None else folder
    names: dict[str, str] = {}
    for path in sorted(folder.glob("model_v*.json")):
        m = read_model(path)
        key = f"{m.run}/{m.checkpoint}"
        if key in names:
            raise ValueError(
                f"{names[key]} and {m.version} both record {key}; "
                "each model needs its own run/checkpoint"
            )
        names[key] = m.version
    return names
