import json
from collections.abc import Callable
from pathlib import Path

import pytest

from repo_standards.plugin_layout import (
    CLAUDE_MANIFEST,
    CODEX_MANIFEST,
    CORE_CONVENTIONS,
    Skill,
    find_skills,
    folders,
    manifest_problems,
    missing_core_conventions,
    plugin_roots,
    root_problems,
)


def test_find_skills_accepts_only_the_two_folders(
    tmp_path: Path, make_plugin: Callable[..., Path]
) -> None:
    plugin = make_plugin(
        tmp_path,
        "sample",
        [
            "conventions/testing",
            "tasks/review",
            "flat",
            "conventions/family/member",
            "other/thing",
        ],
    )
    (plugin / "skills/conventions/SKILL.md").write_text("x", encoding="utf-8")
    skills, problems = find_skills(plugin)
    assert [(skill.kind, skill.name) for skill in skills] == [
        ("conventions", "testing"),
        ("tasks", "review"),
    ]
    assert sorted(
        Path(problem.partition(":")[0]).relative_to(plugin).as_posix()
        for problem in problems
    ) == [
        "skills/conventions/SKILL.md",
        "skills/conventions/family/member/SKILL.md",
        "skills/flat/SKILL.md",
        "skills/other/thing/SKILL.md",
    ]


@pytest.mark.parametrize(
    ("entries", "expected"),
    [
        (None, set()),
        ("./skills/conventions/", {"skills/conventions"}),
        (
            ["./skills/conventions/", "skills/tasks"],
            {"skills/conventions", "skills/tasks"},
        ),
    ],
)
def test_folders_normalizes_manifest_paths(entries: object, expected: set[str]) -> None:
    assert folders(entries) == expected


@pytest.mark.parametrize("entries", [3, ["./skills/", 3], {"a": "b"}])
def test_folders_rejects_other_shapes(entries: object) -> None:
    with pytest.raises(ValueError, match="path or a list of paths"):
        folders(entries)


def test_plugin_roots_lists_the_folders_under_plugins(tmp_path: Path) -> None:
    (tmp_path / "plugins/sqlx").mkdir(parents=True)
    (tmp_path / "plugins/diesel").mkdir()
    (tmp_path / "plugins/README.md").touch()
    (tmp_path / "skills").mkdir()
    assert plugin_roots(tmp_path) == [
        tmp_path / "plugins/diesel",
        tmp_path / "plugins/sqlx",
    ]
    assert plugin_roots(tmp_path / "plugins/sqlx") == []


def test_root_problems_flags_a_plugin_and_skills_at_the_root(
    tmp_path: Path, make_plugin: Callable[..., Path]
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    assert root_problems(tmp_path) == []
    make_plugin(tmp_path / "plugins/sample", "sample", ["flat"])
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin/plugin.json").write_text("{}", encoding="utf-8")
    (tmp_path / ".claude-plugin/marketplace.json").write_text("{}", encoding="utf-8")
    (tmp_path / "skills/testing").mkdir(parents=True)
    (tmp_path / "skills/testing/SKILL.md").write_text("x", encoding="utf-8")
    assert [
        Path(p.partition(":")[0]).relative_to(tmp_path) for p in root_problems(tmp_path)
    ] == [
        Path(".claude-plugin/plugin.json"),
        Path("skills/testing/SKILL.md"),
    ]


def test_missing_core_conventions_ignores_tasks() -> None:
    path = Path("SKILL.md")
    skills = [
        Skill(path, "conventions", "code-style"),
        Skill(path, "tasks", "testing"),
    ]
    assert missing_core_conventions(skills) == [
        name for name in CORE_CONVENTIONS if name != "code-style"
    ]


def test_core_conventions_include_naming() -> None:
    assert "naming" in CORE_CONVENTIONS


def test_manifest_problems_require_one_description_in_both_manifests(
    tmp_path: Path, make_plugin: Callable[..., Path]
) -> None:
    plugin = make_plugin(tmp_path, "sample", ["conventions/testing"])
    for manifest, description in (
        (CLAUDE_MANIFEST, "Tests."),
        (CODEX_MANIFEST, "Old."),
    ):
        (plugin / manifest).write_text(
            json.dumps(
                {
                    "name": "sample",
                    "description": description,
                    "skills": ["./skills/conventions/"],
                }
            ),
            encoding="utf-8",
        )
    assert manifest_problems(plugin, "sample", ["conventions"]) == [
        (
            f"{plugin}: give both manifests the same description: "
            f"{plugin / CLAUDE_MANIFEST}, {plugin / CODEX_MANIFEST}"
        )
    ]
