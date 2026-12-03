from pathlib import Path

import pytest

from repo_standards.references import identities, readme_problems, stale_references

PUBLISHED = {"dev": ["branching", "review"], "design": ["levels"]}


@pytest.mark.parametrize(
    ("text", "found"),
    [
        (
            "Run `dev:review`, then /dev:branching.",
            [("dev", "review"), ("dev", "branching")],
        ),
        ("```sh\ndocker run python:slim\n```", []),
        ("- Keep it. Source: TJ Agents `dev:old`.", []),
        ("Recorded in [`dev:old`](https://github.com/tj-agents/dev/x.md).", []),
        ("Pin python:3.12 and dev@tjentic.", []),
        ("See https://example.org/dev:old.", []),
        ("Base the image on `docker run dev:old` or `FROM dev:old`.", []),
        ("Use `dev:review` and `docker run dev:old`.", [("dev", "review")]),
        ("1. Run it.\n\n   ```sh\n   dev:old\n   ```\n", []),
        ("```\ndev:old\n````\n", []),
        (
            "Moved to [`dev:old`](https://github.com/tjentic/dev-standards/x.md).",
            [("dev", "old")],
        ),
    ],
)
def test_identities_find_current_skill_names(
    text: str, found: list[tuple[str, str]]
) -> None:
    assert identities(text) == found


def test_stale_references_flag_a_name_this_repository_no_longer_publishes(
    tmp_path: Path,
) -> None:
    page = tmp_path / "SKILL.md"
    page.write_text(
        "Use `dev:review`, not `dev:reviewing`. Ask `agent:old`.\n", encoding="utf-8"
    )
    assert stale_references([page], PUBLISHED) == [
        f"{page}: dev:reviewing is not a published skill; name its replacement"
    ]


def test_readme_problems_require_a_row_for_each_skill_of_a_tabled_plugin(
    tmp_path: Path,
) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "Prose names `design:levels`.\n\n| Skill | Covers |\n| --- | --- |\n"
        "| [`dev:review`](plugins/dev/skills/tasks/review/SKILL.md) | Review |\n",
        encoding="utf-8",
    )
    assert readme_problems(readme, PUBLISHED) == [
        f"{readme}: add a table row for dev:branching"
    ]


def test_readme_problems_leave_a_readme_without_a_skills_table(
    tmp_path: Path,
) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("Use `dev:review`.\n", encoding="utf-8")
    assert readme_problems(readme, PUBLISHED) == []
    assert readme_problems(tmp_path / "missing.md", PUBLISHED) == []


def test_stale_references_report_a_file_that_is_not_utf8(tmp_path: Path) -> None:
    page = tmp_path / "notes.md"
    page.write_bytes(b"\xff\xfe`dev:review`")
    assert stale_references([page], PUBLISHED) == [f"{page}: save it as UTF-8"]


def test_readme_problems_read_only_tables_headed_skill(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "| # | What moves |\n| --- | --- |\n| 1 | The client loads `dev:review` |\n",
        encoding="utf-8",
    )
    assert readme_problems(readme, PUBLISHED) == []


def test_readme_problems_report_a_readme_that_is_not_utf8(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_bytes(b"\xff\xfe| Skill |")
    assert readme_problems(readme, PUBLISHED) == [f"{readme}: save it as UTF-8"]


def test_readme_problems_skip_a_row_linking_to_another_project(
    tmp_path: Path,
) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "| Skill | Covers |\n| --- | --- |\n| `dev:review` | Review |\n\n"
        "| Skill | Replaced by |\n| --- | --- |\n"
        "| [`dev:branching`](https://github.com/tj-agents/dev/x.md) | `dev:review` |\n"
        "| [`design:old`](https://github.com/tj-agents/design/x.md) | `dev:review` |\n",
        encoding="utf-8",
    )
    assert readme_problems(readme, PUBLISHED) == [
        f"{readme}: add a table row for dev:branching"
    ]


def test_stale_references_skip_a_row_naming_another_projects_skill(
    tmp_path: Path,
) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "| Skill | Replaced by |\n| --- | --- |\n"
        "| [`dev:old`](https://github.com/tj-agents/dev/x.md) | `dev:review` |\n",
        encoding="utf-8",
    )
    assert stale_references([readme], PUBLISHED) == []


def test_stale_references_skip_a_skills_table_shown_as_code(tmp_path: Path) -> None:
    page = tmp_path / "SKILL.md"
    page.write_text(
        "```markdown\n| Skill | Covers |\n| --- | --- |\n| `dev:example` | x |\n```\n"
        "<!--\n| Skill | Covers |\n| --- | --- |\n| `dev:example` | x |\n-->\n",
        encoding="utf-8",
    )
    assert stale_references([page], PUBLISHED) == []


def test_readme_problems_read_a_row_mentioning_a_comment_marker(
    tmp_path: Path,
) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "| Skill | Covers |\n| --- | --- |\n| `dev:review` | Hides <!-- notes |\n"
        "| `dev:branching` | Ends with --> |\n",
        encoding="utf-8",
    )
    assert readme_problems(readme, PUBLISHED) == []
