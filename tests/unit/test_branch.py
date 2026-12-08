import asyncio
from unittest.mock import AsyncMock

import pytest

from app.helper import git_branch_check
from app.core.exceptions.git_branch_exception import GitBranchNotFoundError

REPO = "https://github.com/user/repo"


def resolve(branch: str) -> str:
    return asyncio.run(git_branch_check.resolve_branch(REPO, branch))


def mock_remote(monkeypatch, *answers: bool):
    monkeypatch.setattr(
        git_branch_check,
        "check_remote_branch_exists",
        AsyncMock(side_effect=list(answers)),
    )

# ========================
# Test 1: бранч существует
# ========================
def test_existing_branch_is_kept(monkeypatch):
    mock_remote(monkeypatch, True)
    assert resolve("dev") == "dev"

# ==================================
# Test 2: no main - switch to master
# ==================================
def test_main_falls_back_to_master(monkeypatch):
    mock_remote(monkeypatch, False, True)
    assert resolve("main") == "master"

# ==================================
# Test 2: no master - switch to main
# ==================================
def test_master_falls_back_to_main(monkeypatch):
    mock_remote(monkeypatch, False, True)
    assert resolve("master") == "main"

# ===========================
# Test 4: Branch dosent exist
# ===========================
def test_unknown_branch_raises(monkeypatch):
    mock_remote(monkeypatch, False)
    with pytest.raises(GitBranchNotFoundError):
        resolve("nil")