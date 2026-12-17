from pathlib import Path

import pytest

from learning_loop.positions import (
    DEFAULT_PATH,
    Position,
    format_table,
    load_positions,
    valid_ids,
)


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "positions.yaml"
    path.write_text(text)
    return path


def rows(n: int = 20, start: int = 1) -> str:
    lines = [
        f"  - {{id: {i}, x_cm: {i}.0, y_cm: -1.5}}" for i in range(start, start + n)
    ]
    return "positions:\n" + "\n".join(lines) + "\n"


def test_shipped_config_is_valid_grid():
    positions = load_positions(DEFAULT_PATH)
    assert [p.id for p in positions] == list(range(1, 21))
    assert len({(p.x_cm, p.y_cm) for p in positions}) == 20
    assert len({p.x_cm for p in positions}) == 4
    assert len({p.y_cm for p in positions}) == 5


def test_load_valid(tmp_path):
    positions = load_positions(write(tmp_path, rows()))
    assert positions[0] == Position(1, 1.0, -1.5)
    assert valid_ids(positions) == set(range(1, 21))


def test_rejects_wrong_count(tmp_path):
    with pytest.raises(ValueError, match="exactly 20"):
        load_positions(write(tmp_path, rows(19)))


def test_rejects_ids_not_1_to_20(tmp_path):
    with pytest.raises(ValueError, match="must be 1..20"):
        load_positions(write(tmp_path, rows(20, start=2)))


def test_rejects_duplicate_id(tmp_path):
    text = rows().replace("id: 20,", "id: 19,")
    with pytest.raises(ValueError, match="unique"):
        load_positions(write(tmp_path, text))


def test_rejects_non_number(tmp_path):
    text = rows().replace("x_cm: 1.0", "x_cm: far")
    with pytest.raises(ValueError, match="number"):
        load_positions(write(tmp_path, text))


def test_rejects_missing_key(tmp_path):
    with pytest.raises(ValueError, match="positions"):
        load_positions(write(tmp_path, "other: 1\n"))


def test_format_table():
    table = format_table([Position(1, 15.0, -12.0)])
    assert "| id | x_cm | y_cm |" in table
    assert "| 1 | 15.0 | -12.0 |" in table
