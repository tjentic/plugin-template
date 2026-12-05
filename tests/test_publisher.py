import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from repo_standards.publisher import (
    AGENTS,
    CLAUDE,
    RENOVATE,
    RENOVATE_PRESET,
    WORKFLOW,
    PublisherError,
    apply,
    plan,
    template_commit,
)

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/template/skills/tasks/new-skill/scripts/check_skills.py"
COMMIT = "b" * 40
NEWER = "c" * 40


def git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "-C",
            str(root),
            *args,
        ],
        check=True,
        capture_output=True,
    )


@pytest.fixture
def publisher(tmp_path: Path, make_plugin: Callable[..., Path]) -> Path:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    (tmp_path / AGENTS).write_text("# Working on sample\n", encoding="utf-8")
    return tmp_path


def check(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(root),
            "--repository-name",
            "sample-standards",
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_apply_gives_a_bare_publisher_the_whole_shape(publisher: Path) -> None:
    assert check(publisher).returncode == 1
    apply(publisher, "sample-standards", COMMIT)
    assert (publisher / CLAUDE).read_text() == "@AGENTS.md\n"
    assert json.loads((publisher / RENOVATE).read_text())["extends"] == [
        RENOVATE_PRESET
    ]
    assert f"tjentic/plugin-template@{COMMIT}\n" in (publisher / WORKFLOW).read_text()
    settings = json.loads((publisher / ".claude/settings.json").read_text())
    assert {"template@tjentic", "python@tjentic"} <= set(settings["enabledPlugins"])
    result = check(publisher)
    assert result.returncode == 0, result.stderr


def test_a_second_apply_changes_nothing(publisher: Path) -> None:
    apply(publisher, "sample-standards", COMMIT)
    before = {p: p.read_bytes() for p in publisher.rglob("*") if p.is_file()}
    apply(publisher, "sample-standards", COMMIT)
    assert plan(publisher, "sample-standards", COMMIT).files == {}
    assert before == {p: p.read_bytes() for p in publisher.rglob("*") if p.is_file()}


def test_apply_moves_the_pin_and_keeps_the_selection(publisher: Path) -> None:
    apply(publisher, "sample-standards", COMMIT, ["documentation"])
    apply(publisher, "sample-standards", NEWER)
    text = (publisher / WORKFLOW).read_text()
    assert NEWER in text
    assert text.endswith("select: |\n            documentation\n")


def test_check_accepts_any_pinned_commit(publisher: Path) -> None:
    apply(publisher, "sample-standards", COMMIT)
    path = publisher / WORKFLOW
    path.write_text(path.read_text().replace(COMMIT, NEWER))
    assert plan(publisher, "sample-standards", None).files == {}


@pytest.mark.parametrize(
    ("relative", "text"),
    [
        (CLAUDE, ""),
        (RENOVATE, '{"extends": ["config:recommended"]}\n'),
        (
            WORKFLOW,
            "name: Plugin\non: [push]\njobs:\n  skills:\n    runs-on: ubuntu-latest\n",
        ),
        (".claude/settings.json", "{}\n"),
    ],
)
def test_check_fails_each_drifted_part(
    publisher: Path, relative: str, text: str
) -> None:
    apply(publisher, "sample-standards", COMMIT)
    (publisher / relative).write_text(text)
    result = check(publisher)
    assert result.returncode == 1
    assert "setup.sh" in result.stderr
    apply(publisher, "sample-standards", COMMIT)
    assert check(publisher).returncode == 0


def test_renovate_keeps_its_other_settings(publisher: Path) -> None:
    (publisher / RENOVATE).write_text(
        '{"extends": ["config:recommended"], "labels": ["deps"]}\n'
    )
    apply(publisher, "sample-standards", COMMIT)
    data = json.loads((publisher / RENOVATE).read_text())
    assert data == {
        "extends": [RENOVATE_PRESET, "config:recommended"],
        "labels": ["deps"],
    }


def test_claude_md_text_moves_to_a_missing_agents_md(publisher: Path) -> None:
    (publisher / AGENTS).unlink()
    (publisher / CLAUDE).write_text("# Working on sample\n")
    apply(publisher, "sample-standards", COMMIT)
    assert (publisher / AGENTS).read_text() == "# Working on sample\n"
    assert (publisher / CLAUDE).read_text() == "@AGENTS.md\n"


def test_two_instruction_files_need_a_person(publisher: Path) -> None:
    (publisher / CLAUDE).write_text("# Other rules\n")
    with pytest.raises(PublisherError, match="merge its instructions"):
        apply(publisher, "sample-standards", COMMIT)
    assert (publisher / CLAUDE).read_text() == "# Other rules\n"


def test_other_jobs_in_the_workflow_need_a_person(publisher: Path) -> None:
    path = publisher / WORKFLOW
    path.parent.mkdir(parents=True)
    path.write_text("jobs:\n  skills: {}\n  checks: {}\n")
    with pytest.raises(PublisherError, match="move the jobs checks"):
        apply(publisher, "sample-standards", COMMIT)


def test_the_template_keeps_its_own_workflow(publisher: Path) -> None:
    assert WORKFLOW not in plan(publisher, "plugin-template", COMMIT).files


@pytest.fixture
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    origin = tmp_path_factory.mktemp("origin")
    git(origin, "init", "-q", "-b", "main")
    git(origin, "commit", "-q", "--allow-empty", "-m", "Start")
    clone = tmp_path_factory.mktemp("template") / "plugin-template"
    git(origin.parent, "clone", "-q", str(origin), str(clone))
    return clone


def test_the_pin_is_the_published_main(template: Path) -> None:
    head = subprocess.check_output(
        ["git", "-C", str(template), "rev-parse", "HEAD"], text=True
    )
    assert template_commit(template) == head.strip()


def test_a_local_commit_is_never_pinned(template: Path) -> None:
    git(template, "commit", "-q", "--allow-empty", "-m", "Local")
    with pytest.raises(PublisherError, match="check out origin/main"):
        template_commit(template)


def test_uncommitted_changes_are_never_pinned(template: Path) -> None:
    (template / "edit.txt").write_text("x")
    with pytest.raises(PublisherError, match="local changes"):
        template_commit(template)
