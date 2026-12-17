"""The 20 fixed start positions for the block."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

COUNT = 20
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "configs" / "positions.yaml"


@dataclass(frozen=True)
class Position:
    id: int
    x_cm: float
    y_cm: float


def _number(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{what} must be a number, got {value!r}")
    return float(value)


def load_positions(path: Path = DEFAULT_PATH) -> list[Position]:
    data = yaml.safe_load(path.read_text())
    if not isinstance(data, dict) or not isinstance(data.get("positions"), list):
        raise ValueError(f"{path}: needs a 'positions' list")
    entries = data["positions"]
    if len(entries) != COUNT:
        raise ValueError(f"{path}: need exactly {COUNT} positions, got {len(entries)}")
    positions = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{path}: each position must be a mapping")
        pid = entry.get("id")
        if isinstance(pid, bool) or not isinstance(pid, int):
            raise ValueError(f"{path}: id must be an integer, got {pid!r}")
        positions.append(
            Position(
                pid,
                _number(entry.get("x_cm"), f"position {pid} x_cm"),
                _number(entry.get("y_cm"), f"position {pid} y_cm"),
            )
        )
    ids = [p.id for p in positions]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: position ids must be unique")
    if sorted(ids) != list(range(1, COUNT + 1)):
        raise ValueError(f"{path}: position ids must be 1..{COUNT}")
    return positions


def valid_ids(positions: list[Position]) -> set[int]:
    return {p.id for p in positions}


def format_table(positions: list[Position]) -> str:
    lines = ["| id | x_cm | y_cm |", "|---|---|---|"]
    lines += [f"| {p.id} | {p.x_cm} | {p.y_cm} |" for p in positions]
    return "\n".join(lines)
