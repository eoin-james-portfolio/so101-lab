"""Create projects/<name> from projects/_template.

Usage: uv run python scripts/new-project.py <name> "<one-line description>"

It copies the template, renames my-project / my_project, sets the description,
adds the project's src to the coverage sources in the root pyproject.toml and
adds a row to the table in projects/README.md. It does not run uv.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PLACEHOLDER_DESCRIPTION = "<one line: what this project does with the arm>"
REPO_ROOT = Path(__file__).resolve().parent.parent
# Import names a project package must not take: it would shadow them.
RESERVED = {"so101", "lerobot", "torch", "torchvision", "numpy", "scripts", "tests"}


class ScaffoldError(Exception):
    """The project cannot be created; the message says why."""


def check_name(root: Path, name: str) -> None:
    if not NAME_RE.fullmatch(name):
        raise ScaffoldError(
            f"bad name {name!r}: use lowercase kebab-case, for example 'my-arm-task'"
        )
    if name == "_template":
        raise ScaffoldError("'_template' is the template itself, pick another name")
    if name.replace("-", "_") in RESERVED:
        raise ScaffoldError(f"{name!r} would shadow an existing package, pick another")
    if (root / "projects" / name).exists():
        raise ScaffoldError(f"projects/{name} already exists")


def copy_template(root: Path, name: str, description: str) -> Path:
    template = root / "projects" / "_template"
    target = root / "projects" / name
    if not template.is_dir():
        raise ScaffoldError("projects/_template is missing")
    shutil.copytree(template, target)
    old_pkg = target / "src" / "my_project"
    if old_pkg.is_dir():
        old_pkg.rename(target / "src" / name.replace("-", "_"))
    for path in target.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue  # binary file, leave as is
        text = text.replace("my-project", name)
        text = text.replace("my_project", name.replace("-", "_"))
        text = text.replace(PLACEHOLDER_DESCRIPTION, description)
        path.write_text(text)
    return target


def with_coverage_source(text: str, name: str) -> str:
    match = re.search(
        r"(\[tool\.coverage\.run\].*?\nsource = \[\n)(.*?)(\n\])", text, re.S
    )
    if not match:
        raise ScaffoldError("no [tool.coverage.run] source list in pyproject.toml")
    line = f'    "projects/{name}/src",'
    body = match.group(2)
    new_body = body if line in body.splitlines() else f"{body}\n{line}"
    return text[: match.start(2)] + new_body + text[match.end(2) :]


def with_table_row(text: str, name: str, description: str) -> str:
    lines = text.splitlines()
    rows = [i for i, line in enumerate(lines) if line.startswith("| [")]
    if not rows:
        raise ScaffoldError("no project table in projects/README.md")
    lines.insert(rows[-1] + 1, f"| [{name}]({name}/) | {description} | Started |")
    return "\n".join(lines) + "\n"


def create_project(root: Path, name: str, description: str) -> Path:
    check_name(root, name)
    description = description.strip()
    if (
        not description
        or "\n" in description
        or '"' in description
        or "|" in description
        or "\\" in description
    ):
        raise ScaffoldError(
            "description must be one line with no double quotes, '|' or backslashes"
        )
    # Work out both edits before copying, so a failure leaves nothing behind.
    pyproject = root / "pyproject.toml"
    readme = root / "projects" / "README.md"
    new_pyproject = with_coverage_source(pyproject.read_text(), name)
    new_readme = with_table_row(readme.read_text(), name, description)
    target = copy_template(root, name, description)
    pyproject.write_text(new_pyproject)
    readme.write_text(new_readme)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name", help="kebab-case project name")
    parser.add_argument("description", help="one-line description")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        create_project(args.root, args.name, args.description)
    except ScaffoldError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1
    print(f"Created projects/{args.name}. Next:")
    print("  uv sync --dev --all-packages")
    print(f"  uv run pytest projects/{args.name}")
    print(f"Then fill in Goal and Expected results in projects/{args.name}/README.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
