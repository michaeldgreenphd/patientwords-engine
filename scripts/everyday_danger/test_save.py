"""The saving step of the workflow, tried on a small copy of the branch instead of GitHub."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from . import ROOT

BRANCH = "claude/everyday-danger-repair"
WHO = {f"GIT_{role}_{what}": value for role in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "Test"), ("EMAIL", "test@example.invalid"))}


def git(where: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | WHO
    return subprocess.run(["git", *args], cwd=where, env=env, check=True, capture_output=True, text=True).stdout.strip()


def commit(where: Path, name: str, text: str) -> None:
    (where / name).parent.mkdir(parents=True, exist_ok=True)
    (where / name).write_text(text, encoding="utf-8")
    git(where, "add", "-A")
    git(where, "commit", "-q", "-m", name)
    git(where, "push", "-q", "origin", f"HEAD:{BRANCH}")


@pytest.fixture
def places(tmp_path: Path) -> tuple[Path, Path, Path]:
    """The branch on the server, a work tree of someone else, and the shallow checkout of a job."""
    server, other, job = tmp_path / "server.git", tmp_path / "other", tmp_path / "job"
    git(tmp_path, "init", "-q", "--bare", str(server))
    git(server, "config", "uploadpack.allowFilter", "true")
    git(server, "config", "uploadpack.allowAnySHA1InWant", "true")
    git(tmp_path, "init", "-q", str(other))
    git(other, "remote", "add", "origin", f"file://{server}")
    here = other / "scripts/everyday_danger"
    here.mkdir(parents=True)
    for name in ("__init__.py", "worker.py", "save.sh"):
        shutil.copy(ROOT / "scripts/everyday_danger" / name, here / name)
    for n in range(6):
        commit(other, "data/exploratory/everyday_danger/notes.txt", f"version {n}")
        commit(other, f"elsewhere/{n}.txt", f"{n}")
    git(tmp_path, "clone", "-q", "--depth", "1", "--filter=blob:none", "--branch", BRANCH, f"file://{server}", str(job))
    return server, other, job


def save(job: Path, server: Path, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    tools = tmp_path / "bin"
    tools.mkdir(exist_ok=True)
    if not (tools / "python").exists():
        (tools / "python").symlink_to(sys.executable)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT")}
    env |= dict(PATH=f"{tools}:{env['PATH']}", GITHUB_REF=f"refs/heads/{BRANCH}", GITHUB_RUN_ID="17", LABEL="test-01", TOKEN="none", GITHUB_REPOSITORY="a/b",
                OUTPUT_DIR=str(tmp_path / "results"), SAVE_TO=f"file://{server}")
    return subprocess.run(["bash", "scripts/everyday_danger/save.sh"], cwd=job, env=env, capture_output=True, text=True, timeout=60, check=False)


def results(tmp_path: Path) -> None:
    (tmp_path / "results").mkdir()
    (tmp_path / "results/test-01-1.gemma.none.0.json").write_text(json.dumps(dict(rows=[1])), encoding="utf-8")


def test_new_files_go_on_top_of_a_branch_that_has_moved_on(places: tuple[Path, Path, Path], tmp_path: Path) -> None:
    server, other, job = places
    results(tmp_path)
    commit(other, "data/exploratory/everyday_danger/notes.txt", "version from someone else")
    before = git(server, "rev-parse", BRANCH)
    done = save(job, server, tmp_path)
    assert done.returncode == 0, done.stderr
    assert git(server, "rev-parse", f"{BRANCH}^") == before
    assert git(server, "show", f"{BRANCH}:data/exploratory/everyday_danger/notes.txt") == "version from someone else"
    assert git(server, "show", f"{BRANCH}:elsewhere/3.txt") == "3"
    assert json.loads(git(server, "show", f"{BRANCH}:data/exploratory/everyday_danger/raw/test-01-1.gemma.none.0.json")) == dict(rows=[1])
    assert git(server, "diff", "--name-status", f"{BRANCH}^", BRANCH) == "A\tdata/exploratory/everyday_danger/raw/test-01-1.gemma.none.0.json"
    assert git(server, "log", "-1", "--format=%an %s", BRANCH) == "github-actions[bot] Record exploratory everyday danger job test-01, run 17"


def test_the_history_of_the_branch_is_not_fetched(places: tuple[Path, Path, Path], tmp_path: Path) -> None:
    server, other, job = places
    results(tmp_path)
    commit(other, "elsewhere/new.txt", "new")
    assert save(job, server, tmp_path).returncode == 0
    assert int(git(job, "rev-list", "--count", "FETCH_HEAD")) == 1 < int(git(server, "rev-list", "--count", BRANCH))


def test_nothing_new_makes_no_commit(places: tuple[Path, Path, Path], tmp_path: Path) -> None:
    server, _, job = places
    (tmp_path / "results").mkdir()
    before = git(server, "rev-parse", BRANCH)
    assert save(job, server, tmp_path).returncode == 0
    assert git(server, "rev-parse", BRANCH) == before
