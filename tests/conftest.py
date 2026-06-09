"""Shared fixtures for highspecwindows tests."""

import pathlib
import yaml
import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"


@pytest.fixture
def repo_root():
    return REPO_ROOT


@pytest.fixture
def workflows_dir():
    return WORKFLOWS_DIR


@pytest.fixture
def all_workflow_paths():
    """Return sorted list of all .yml workflow files."""
    return sorted(WORKFLOWS_DIR.glob("*.yml"))


@pytest.fixture
def all_workflows(all_workflow_paths):
    """Return list of (path, parsed_yaml) tuples for every workflow."""
    result = []
    for p in all_workflow_paths:
        with open(p) as f:
            data = yaml.safe_load(f)
        result.append((p, data))
    return result


@pytest.fixture
def install_script(repo_root):
    return repo_root / "install.sh"
