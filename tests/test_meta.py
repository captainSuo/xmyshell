import tomllib
from importlib import metadata
from pathlib import Path

from xmyshell import meta


PROJECT_ROOT = Path(__file__).parent.parent


def _project_version() -> str:
    with (PROJECT_ROOT / "pyproject.toml").open("rb") as file:
        return tomllib.load(file)["project"]["version"]


def test_version_falls_back_to_pyproject_without_distribution_metadata(monkeypatch):
    monkeypatch.setattr(meta, "_version_from_metadata", lambda: None)

    assert meta._installed_version() == _project_version()


def test_version_does_not_fail_without_any_metadata(monkeypatch):
    monkeypatch.setattr(meta, "_version_from_metadata", lambda: None)
    monkeypatch.setattr(meta, "_version_from_pyproject", lambda: None)

    def missing_version(name):
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(metadata, "version", missing_version)

    assert meta._installed_version() == "unknown"
