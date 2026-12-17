"""Create projects/<name> from projects/_template.

Usage: uv run python scripts/new-project.py <name> "<one-line description>"

It copies the template, renames my-project / my_project, sets the description,
adds the project's src to the coverage sources in the root pyproject.toml and
adds a row to the table in projects/README.md. It does not run uv. On any
failure it leaves the repo as it was.
"""

import argparse
import importlib.util
import re
import shutil
import sys
import tomllib
from pathlib import Path

NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PLACEHOLDER_DESCRIPTION = "<one line: what this project does with the arm>"
REPO_ROOT = Path(__file__).resolve().parent.parent
# Import names a project package must not take, on top of the stdlib and
# anything installed: it would shadow them.
RESERVED = {"so101", "scripts", "tests", "test"}


class ScaffoldError(Exception):
    """The project cannot be created; the message says why."""


def check_name(root: Path, name: str) -> None:
    if not NAME_RE.fullmatch(name):
        raise ScaffoldError(
            f"bad name {name!r}: use lowercase kebab-case, for example 'my-arm-task'"
        )
    if name == "_template":
        raise ScaffoldError("'_template' is the template itself, pick another name")
    module = name.replace("-", "_")
    if (
        module in RESERVED
        or module in sys.stdlib_module_names
        or importlib.util.find_spec(module) is not None
    ):
        raise ScaffoldError(f"{name!r} would shadow an existing module, pick another")
    if (root / "projects" / name).exists():
        raise ScaffoldError(f"projects/{name} already exists")


def check_description(description: str) -> str:
    description = description.strip()
    if not description or any(c in description for c in '\n"|\\'):
        raise ScaffoldError(
            "description must be one line with no double quotes, '|' or backslashes"
        )
    return description


def fill_in(folder: Path, name: str, description: str) -> None:
    """Rename the template's placeholders inside a copied folder."""
    module = name.replace("-", "_")
    old_pkg = folder / "src" / "my_project"
    if old_pkg.is_dir():
        old_pkg.rename(folder / "src" / module)
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue  # binary file, leave as is
        text = text.replace("my-project", name).replace("my_project", module)
        path.write_text(text.replace(PLACEHOLDER_DESCRIPTION, description))


def with_coverage_source(text: str, name: str) -> str:
    """Return the root pyproject text with the project's src in coverage."""
    entry = f"projects/{name}/src"
    try:
        sources = tomllib.loads(text)["tool"]["coverage"]["run"]["source"]
    except (tomllib.TOMLDecodeError, KeyError) as err:
        raise ScaffoldError(
            "no [tool.coverage.run] source list in pyproject.toml"
        ) from err
    if entry in sources:
        return text
    table = text.find("[tool.coverage.run]")
    start = text.find("source = [", table)
    end = text.find("]", start)
    if table < 0 or start < 0 or end < 0:
        raise ScaffoldError("no [tool.coverage.run] source list in pyproject.toml")
    body = text[start + len("source = [") : end].rstrip()
    if body and not body.endswith((",", "[")):
        body += ","
    new = f'{text[: start + len("source = [")]}{body}\n    "{entry}",\n{text[end:]}'
    # Never write a file that does not parse to the list we meant.
    new_sources = tomllib.loads(new)["tool"]["coverage"]["run"]["source"]
    if new_sources != [*sources, entry]:
        raise ScaffoldError("could not add the coverage source cleanly")
    return new


def with_table_row(text: str, name: str, description: str) -> str:
    lines = text.splitlines()
    rows = [i for i, line in enumerate(lines) if line.startswith("| [")]
    if not rows:
        raise ScaffoldError("no project table in projects/README.md")
    lines.insert(rows[-1] + 1, f"| [{name}]({name}/) | {description} | Started |")
    return "\n".join(lines) + "\n"


def create_project(root: Path, name: str, description: str) -> Path:
    check_name(root, name)
    description = check_description(description)
    template = root / "projects" / "_template"
    if not template.is_dir():
        raise ScaffoldError("projects/_template is missing")
    pyproject = root / "pyproject.toml"
    readme = root / "projects" / "README.md"
    old_pyproject = pyproject.read_text()
    old_readme = readme.read_text()
    new_pyproject = with_coverage_source(old_pyproject, name)
    new_readme = with_table_row(old_readme, name, description)

    # Build in a hidden folder and rename at the end, so a failure part way
    # never leaves a half-made projects/<name>.
    target = root / "projects" / name
    staging = root / "projects" / f".{name}.partial"
    written: list[tuple[Path, str]] = []
    try:
        shutil.copytree(template, staging)
        fill_in(staging, name, description)
        for path, old, new in (
            (pyproject, old_pyproject, new_pyproject),
            (readme, old_readme, new_readme),
        ):
            path.write_text(new)
            written.append((path, old))
        staging.rename(target)
    except OSError as err:
        shutil.rmtree(staging, ignore_errors=True)
        for path, old in written:
            path.write_text(old)
        raise ScaffoldError(f"could not create projects/{name}: {err}") from err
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
