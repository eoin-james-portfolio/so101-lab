"""``so101-loop``: positions, triage and version manifests."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from learning_loop import manifest, triage
from learning_loop.positions import format_table, load_positions, valid_ids


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="so101-loop", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("positions", help="print the 20 start positions")

    t = sub.add_parser("triage", help="results and failures from trials.jsonl")
    t.add_argument("trials", nargs="+", type=Path, help="trials.jsonl file(s)")
    t.add_argument("--markdown", type=Path, help="also write the report here")
    t.add_argument(
        "--manifests",
        type=Path,
        help="manifest folder; names rows by model version "
        f"(default {manifest.MANIFEST_DIR})",
    )

    m = sub.add_parser("manifest", help="write a version manifest")
    msub = m.add_subparsers(dest="kind", required=True)

    d = msub.add_parser("new-dataset", help="record a dataset version")
    d.add_argument("version", help="dataset_vN")
    d.add_argument("--repo-id", default="", help="LeRobot repo id")
    d.add_argument("--root", help="local dataset folder")
    d.add_argument("--episodes", type=int, required=True)
    d.add_argument("--parent", help="dataset version this one extends")
    d.add_argument("--added", required=True, help="what was added and why")

    mo = msub.add_parser("new-model", help="record a model version")
    mo.add_argument("version", help="model_vN")
    mo.add_argument("--dataset", required=True, help="dataset_vN it was trained on")
    mo.add_argument("--run", required=True, help="training run folder name")
    mo.add_argument("--checkpoint", required=True)
    mo.add_argument("--steps", type=int, required=True)
    mo.add_argument("--parent", help="model version it follows")

    for p in (d, mo):
        p.add_argument("--dir", type=Path, help="manifest folder")
    return parser


def _triage(args: argparse.Namespace) -> int:
    rows = triage.read_trials(args.trials)
    names = manifest.model_names(args.manifests)
    summaries = triage.summarise(rows, valid_ids(load_positions()), names)
    text = triage.markdown(summaries)
    print(text, end="")
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(text)
    return 0


def _manifest(args: argparse.Namespace) -> int:
    if args.kind == "new-dataset":
        version: manifest.DatasetVersion | manifest.ModelVersion = (
            manifest.DatasetVersion(
                version=args.version,
                repo_id=args.repo_id,
                root=args.root,
                episodes=args.episodes,
                parent=args.parent,
                added=args.added,
            )
        )
    else:
        version = manifest.ModelVersion(
            version=args.version,
            dataset=args.dataset,
            run=args.run,
            checkpoint=args.checkpoint,
            steps=args.steps,
            parent=args.parent,
        )
    print(manifest.write_manifest(version, args.dir))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "positions":
            print(format_table(load_positions()))
            return 0
        if args.command == "triage":
            return _triage(args)
        return _manifest(args)
    except (ValueError, OSError) as e:
        print(f"so101-loop: {e}", file=sys.stderr)
        return 1


def cli() -> None:
    sys.exit(main())
