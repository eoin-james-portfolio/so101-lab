"""Triage: success and failures per model version, from ``trials.jsonl``."""

import json
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from act_policy import trials
from act_policy.policy_check import run_name

STAGES = trials.STAGES
INVALID = "invalid"


@dataclass(frozen=True)
class Summary:
    model: str
    scored: int
    successes: int
    failures_by_stage: dict[str, int]
    failures_by_position: dict[str, int]
    invalid_positions: int
    mean_control_hz: float | None

    @property
    def rate(self) -> float:
        return self.successes / self.scored if self.scored else 0.0


def read_trials(paths: Iterable[Path]) -> list[dict[str, Any]]:
    rows = []
    for path in paths:
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{lineno}: not valid JSON ({e})") from e
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{lineno}: expected a JSON object")
            rows.append(row)
    return rows


def model_key(row: Mapping[str, Any]) -> str:
    """``<training run>/<checkpoint>``, the key a manifest model name replaces."""
    run, from_path = run_name(Path(str(row.get("policy") or "?")))
    return f"{run}/{row.get('checkpoint') or from_path or '?'}"


def _position(row: Mapping[str, Any], valid: set[int]) -> str:
    raw = str(row.get("start_position", "")).strip()
    if raw.isdigit() and int(raw) in valid:
        return str(int(raw))
    return INVALID


def summarise(
    rows: Iterable[Mapping[str, Any]],
    valid: set[int],
    names: Mapping[str, str] | None = None,
) -> list[Summary]:
    """One summary per model, interrupted trials left out."""
    names = names or {}
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        if row.get("interrupted"):
            continue
        key = model_key(row)
        groups.setdefault(names.get(key, key), []).append(row)
    out = []
    for model, group in sorted(groups.items()):
        fails = [r for r in group if not r.get("success")]
        positions = [_position(r, valid) for r in group]
        hz = [r["control_hz"] for r in group if r.get("control_hz") is not None]
        out.append(
            Summary(
                model=model,
                scored=len(group),
                successes=len(group) - len(fails),
                failures_by_stage=dict(Counter(str(r.get("stage")) for r in fails)),
                failures_by_position=dict(
                    Counter(
                        p
                        for r, p in zip(group, positions, strict=True)
                        if not r.get("success")
                    )
                ),
                invalid_positions=positions.count(INVALID),
                mean_control_hz=sum(hz) / len(hz) if hz else None,
            )
        )
    return out


def _position_order(item: tuple[str, int]) -> tuple[int, int, int]:
    position, count = item
    return (-count, position == INVALID, 0 if position == INVALID else int(position))


def markdown(summaries: list[Summary]) -> str:
    if not summaries:
        return "No scored trials.\n"
    lines = [
        "## Results",
        "",
        "| model | trials | successes | success rate | mean control Hz |",
        "|---|---|---|---|---|",
    ]
    for s in summaries:
        hz = "n/a" if s.mean_control_hz is None else f"{s.mean_control_hz:.1f}"
        lines.append(
            f"| {s.model} | {s.scored} | {s.successes} | {s.rate:.0%} | {hz} |"
        )
    lines += [
        "",
        "## Failures by stage (furthest stage reached)",
        "",
        "| model | " + " | ".join(STAGES) + " |",
        "|---|" + "---|" * len(STAGES),
    ]
    for s in summaries:
        counts = " | ".join(str(s.failures_by_stage.get(st, 0)) for st in STAGES)
        lines.append(f"| {s.model} | {counts} |")
    lines += [
        "",
        "## Failures by start position (count in brackets)",
        "",
        "| model | positions |",
        "|---|---|",
    ]
    for s in summaries:
        ordered = sorted(s.failures_by_position.items(), key=_position_order)
        cell = ", ".join(f"{p} ({n})" for p, n in ordered) or "none"
        lines.append(f"| {s.model} | {cell} |")
    notes = [
        f"{s.model}: {s.invalid_positions} trial(s) with a start position "
        "that is not 1..20"
        for s in summaries
        if s.invalid_positions
    ]
    for s in summaries:
        unknown = sum(n for st, n in s.failures_by_stage.items() if st not in STAGES)
        if unknown:
            notes.append(
                f"{s.model}: {unknown} failed trial(s) with a stage that is not one "
                f"of {', '.join(STAGES)}"
            )
    if notes:
        lines += ["", *notes]
    return "\n".join(lines) + "\n"
