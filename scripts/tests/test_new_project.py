import importlib.util
import shutil
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "new-project.py"
REPO = SCRIPT.parent.parent


def load_script():
    spec = importlib.util.spec_from_file_location("new_project", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


new_project = load_script()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A temp copy of the repo files the script touches."""
    shutil.copytree(REPO / "projects" / "_template", tmp_path / "projects/_template")
    shutil.copy(REPO / "pyproject.toml", tmp_path / "pyproject.toml")
    shutil.copy(REPO / "projects" / "README.md", tmp_path / "projects/README.md")
    return tmp_path


def test_happy_path(root: Path, capsys: pytest.CaptureFixture[str]):
    code = new_project.main(["--root", str(root), "pick-cube", "Pick up a cube."])
    assert code == 0
    target = root / "projects" / "pick-cube"
    assert not (target / "src" / "my_project").exists()
    assert (target / "src" / "pick_cube" / "__init__.py").is_file()
    assert (target / "configs" / ".gitkeep").is_file()

    pyproject = (target / "pyproject.toml").read_text()
    assert 'name = "pick-cube"' in pyproject
    assert 'packages = ["src/pick_cube"]' in pyproject
    assert 'description = "Pick up a cube."' in pyproject
    assert "my-project" not in pyproject and "my_project" not in pyproject
    assert "import pick_cube" in (target / "tests/test_smoke.py").read_text()
    assert (target / "README.md").read_text().startswith("# pick-cube")
    for path in target.rglob("*"):
        if path.is_file():
            text = path.read_text()
            assert "my-project" not in text and "my_project" not in text

    coverage = (root / "pyproject.toml").read_text()
    assert '    "projects/pick-cube/src",\n]' in coverage
    assert (
        "| [pick-cube](pick-cube/) | Pick up a cube. | Started |"
        in (root / "projects/README.md").read_text()
    )
    assert "uv sync --dev --all-packages" in capsys.readouterr().out


def test_coverage_edit_keeps_rest_of_file(root: Path):
    before = (root / "pyproject.toml").read_text()
    new_project.main(["--root", str(root), "pick-cube", "Pick up a cube."])
    after = (root / "pyproject.toml").read_text()
    assert after.replace('    "projects/pick-cube/src",\n', "") == before


@pytest.mark.parametrize("name", ["Bad", "my_proj", "a-", "a--b", "1abc", ""])
def test_bad_name(root: Path, name: str, capsys: pytest.CaptureFixture[str]):
    assert new_project.main(["--root", str(root), name, "x"]) == 1
    assert "bad name" in capsys.readouterr().err
    assert sorted(p.name for p in (root / "projects").iterdir()) == [
        "README.md",
        "_template",
    ]


def test_existing_folder(root: Path, capsys: pytest.CaptureFixture[str]):
    (root / "projects" / "taken").mkdir()
    before = (root / "pyproject.toml").read_text()
    assert new_project.main(["--root", str(root), "taken", "x"]) == 1
    assert "already exists" in capsys.readouterr().err
    assert (root / "pyproject.toml").read_text() == before


def test_template_name(root: Path, capsys: pytest.CaptureFixture[str]):
    assert new_project.main(["--root", str(root), "_template", "x"]) == 1
    assert "_template" in capsys.readouterr().err


def test_backslash_in_description_is_refused(root: Path):
    code = new_project.main(["--root", str(root), "grip-test", r"Uses C:\data"])
    assert code == 1
    assert not (root / "projects" / "grip-test").exists()


@pytest.mark.parametrize("name", ["so101", "lerobot", "torch", "hw-setup"])
def test_name_that_clashes_with_a_package_is_refused(root: Path, name: str):
    (root / "projects" / "hw-setup").mkdir(exist_ok=True)
    code = new_project.main(["--root", str(root), name, "Clash."])
    assert code == 1
    assert not (root / "projects" / name / "pyproject.toml").exists()


def test_failure_after_copy_leaves_nothing_behind(root: Path):
    pyproject = root / "pyproject.toml"
    pyproject.write_text(pyproject.read_text().replace("[tool.coverage.run]", ""))
    before = (root / "projects/README.md").read_text()
    code = new_project.main(["--root", str(root), "pick-cube", "Pick up a cube."])
    assert code == 1
    assert not (root / "projects" / "pick-cube").exists()
    assert (root / "projects/README.md").read_text() == before
    code = new_project.main(["--root", str(root), "pick-cube", "Pick up a cube."])
    assert code == 1  # still refused for the same reason, not "already exists"


@pytest.mark.parametrize("name", ["random", "logging", "datasets", "yaml"])
def test_stdlib_or_installed_module_name_is_refused(root: Path, name: str):
    code = new_project.main(["--root", str(root), name, "Clash."])
    assert code == 1
    assert not (root / "projects" / name).exists()


def test_last_coverage_entry_without_comma_stays_valid_toml(root: Path):
    import tomllib

    pyproject = root / "pyproject.toml"
    text = pyproject.read_text()
    last = tomllib.loads(text)["tool"]["coverage"]["run"]["source"][-1]
    pyproject.write_text(text.replace(f'"{last}",', f'"{last}"'))
    assert new_project.main(["--root", str(root), "pick-cube", "Pick."]) == 0
    sources = tomllib.loads(pyproject.read_text())["tool"]["coverage"]["run"]["source"]
    assert sources[-2:] == [last, "projects/pick-cube/src"]


def test_failure_during_copy_leaves_nothing_behind(root: Path, monkeypatch):
    before_pyproject = (root / "pyproject.toml").read_text()

    def boom(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(new_project, "fill_in", boom)
    assert new_project.main(["--root", str(root), "pick-cube", "Pick."]) == 1
    assert not (root / "projects" / "pick-cube").exists()
    assert {p.name for p in (root / "projects").iterdir()} == {"_template", "README.md"}
    assert (root / "pyproject.toml").read_text() == before_pyproject


def test_failure_writing_readme_restores_pyproject(root: Path, monkeypatch):
    before = (root / "pyproject.toml").read_text()
    readme = root / "projects" / "README.md"
    real_write = Path.write_text

    def write_text(self, *args, **kwargs):
        if self == readme:
            raise OSError("read-only")
        return real_write(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", write_text)
    assert new_project.main(["--root", str(root), "pick-cube", "Pick."]) == 1
    assert (root / "pyproject.toml").read_text() == before
    assert not (root / "projects" / "pick-cube").exists()
