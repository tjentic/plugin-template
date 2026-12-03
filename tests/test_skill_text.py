import time
from pathlib import Path

import pytest

from repo_standards.plugin_layout import Skill
from repo_standards.skill_text import (
    harness_mentions,
    opening,
    text_problems,
    text_warnings,
)

CONVENTION = Skill(Path("SKILL.md"), "conventions", "testing")
TASK = Skill(Path("SKILL.md"), "tasks", "review")
CHECKED = "# Testing\n\nOwns tests.\n\n## Check\n\nCheck the tests.\n"


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("# Testing\n\nOwns tests.\n", "Owns tests."),
        ("# Testing\n\n## Agreed\n\nOwns tests.\n", "Owns tests."),
        ("# Testing\n\n```text\nexample\n```\n\nOwns tests.\n", "Owns tests."),
        ("# Testing\n", ""),
        ("# T\n\nOwns x:\n- a\n- b\n---\n\nMore.\n", "Owns x:"),
        ("# T\n\nOwns x:\n- a\n  more\n---\n", "Owns x:"),
        ("# T\n\n    <!-- generated -->\n\nOwns x.\n", "Owns x."),
        ("# Testing\n\n<!-- note -->\n  ## Agreed\nOwns tests.\n", "Owns tests."),
        ("Testing\n=======\n\nOwns tests.\n", "Owns tests."),
        ("Testing\n-------\n\nOwns tests.\n", "Owns tests."),
        ("Testing\nmore\n=======\n\nOwns tests.\n", "Owns tests."),
        ("# T\n\nIntro\n    ---\nOwns x.\n", "Intro"),
    ],
)
def test_opening_is_the_first_text_after_the_title(body: str, expected: str) -> None:
    assert opening(body) == expected


def test_text_problems_require_a_convention_to_open_with_owns() -> None:
    body = "# Testing\n\nWrite tests.\n\n## Check\n\nCheck the tests.\n"
    assert text_problems(CONVENTION, body, body, "python") == [
        "SKILL.md: open the convention with `Owns …`, what it governs"
    ]


@pytest.mark.parametrize(
    "body",
    [
        "# Testing\n\nOwns tests.\n",
        "# Testing\n\nOwns tests.\n\n### Check\n",
        "# Testing\n\nOwns tests.\n\n```markdown\n## Check\n```\n",
        "# Testing\n\nOwns tests.\n\n## Check\n\nCheck it.\n\n## Examples\n",
        "# Testing\n\nOwns tests.\n<!--\n## Check\n-->\n",
    ],
)
def test_text_problems_require_a_convention_to_end_with_a_check(body: str) -> None:
    assert text_problems(CONVENTION, body, body, "python") == [
        "SKILL.md: end the convention with a `## Check`"
    ]


def test_text_problems_pass_a_convention_written_as_the_template_says() -> None:
    assert text_problems(CONVENTION, CHECKED, CHECKED, "python") == []


def test_text_problems_leave_a_task_free_to_open_its_own_way() -> None:
    body = "# Review\n\n1. Read the change.\n"
    assert text_problems(TASK, body, body, "dev") == []


@pytest.mark.parametrize(
    ("text", "lines"),
    [
        ("Run `tj review` first.", [1]),
        ("Use `tj`.", [1]),
        ("Where TJentic runs, it records the level.", [1]),
        ("Ask TJ for the lane.", [1]),
        ("Then run tj handoff.", [1]),
        ("Rules first.\n\nWhere TJentic runs, ask it.", [3]),
        ("- Keep it. Source: TJ Agents `cpp:style`.", []),
        ("- Keep it. Source: Tommy; TJentic `AGENTS.md`.", []),
        ("- Keep it. Source: Tommy, 2026-11-30 (\n  'part of tjentic').", []),
        ("- Keep it. Source: Tommy.\n- Where TJentic runs, ask it.", [2]),
        ("TJ Agents shipped this rule first.", [1]),
        ("- Keep it. Source: TJ Agents\n  `cpp:style`.", []),
        ("```sh\ntj review\n```", []),
        ("````md\n```\nTJ inside\n", [3]),
        ("Rules.\n\n```sh\ntj review\n", [4]),
        ("- ```sh\n  tj review\n  ```\n\nTJ here", [5]),
        ("<!--\n```\n-->\n\nTJ here", [5]),
        ("- Keep it. Source: Tommy, after\n  #150 broke TJ Agents' hooks.", []),
        ("Source: Tommy, option B. Run `tj review` after.", [1]),
        ("Open one with `<!--`.\n\nTJ here.\n\nClose with `-->`.", [3]),
        ("```x``` is inline.\nRun `tj review`.", [2]),
        ("    ```\nTJ\n", [2]),
        ("<!-- moved from TJ Agents -->\nKeep it.", []),
        ("Keep X (Source: Tommy). Then run `tj review` after.", [1]),
        ("- Keep it. Source: Tommy, e.g. TJ said so.", []),
        ("Source: Tommy, 2026-12-01. `tj handoff` refuses it.", [1]),
        ("Source: Tommy\n# Heading\nTJentic runs.", [3]),
        ("1. Step.\n\n   ```sh\n   tj claude\n   ```\n", []),
        ("| a | Source: Tommy |\n| b | run `tj review` |", [2]),
        ("The tjentic marketplace lists it.", []),
        ("Use TJX_HOME and mTJ.", []),
        ("- Keep it. Source: Tommy\n>TJ quoted\n", [2]),
        ("- Keep. Source: Tommy, 2026-11-30\n**Why:** TJentic reloads it.", [2]),
        (
            "Use `` ` `` for code and `<!--` to open.\n\nTJ runs it.\n\nClose `-->`.",
            [3],
        ),
        ("Write <!-- in HTML.\n\nTJ runs it.\n\nThen -->.", [3]),
        (
            "- Do:\n  - ```sh\n    uv sync\n  - Then TJ runs.\n  - Or:\n    ```sh\n    ```\n",
            [4],
        ),
        ("<!-->\n\nTJ runs it.\n\n<!-- end -->\n", [3]),
        ("- Keep it. Source: Tommy, cf. TJ Agents' rule.", []),
        ("- Keep it. Source: Tommy, asked: No. TJentic reloads it.", [1]),
        (
            "- ```yaml\n  steps:\n    - uses: x\n  ```\n- TJ next\n\n```sh\nrun\n```\n",
            [5],
        ),
        ("- ```sh\n  run\n\nTJ runs it.\n\n```sh\nx\n```\n", [4]),
    ],
)
def test_harness_mentions_find_rule_text_naming_tjentic(
    text: str, lines: list[int]
) -> None:
    assert harness_mentions(text) == lines


def test_text_problems_reject_a_harness_name_in_a_generic_plugin() -> None:
    text = CHECKED + "\nWhere TJentic runs, it merges.\n"
    assert text_problems(CONVENTION, text, text, "design") == [
        "SKILL.md: design is a generic plugin, so its rules name no harness; lines 9"
    ]


@pytest.mark.parametrize("plugin", ["personal", "work", "company", "template"])
def test_text_problems_let_a_setting_plugin_name_the_harness(plugin: str) -> None:
    text = CHECKED + "\nRun `tj handoff`.\n"
    assert text_problems(CONVENTION, text, text, plugin) == []


def test_text_warnings_ask_a_task_for_a_check() -> None:
    body = "# Review\n\n1. Read the change.\n"
    assert text_warnings(TASK, body, "Use to review a change.") == [
        "SKILL.md: end the task with a `## Check`"
    ]


@pytest.mark.parametrize(
    ("description", "warned"),
    [
        ("Use when naming a skill.", False),
        ("Use to draft a reply.", False),
        ("Choose a lane before delegating work.", False),
        ("Review a documentation change in one pass.", True),
        ("Rename a skill while keeping its links.", True),
        ("Run after every merge to prune branches.", False),
        ("Reference for the script API. Use it for resume and gotchas.", False),
        ("Pick a lane (use for delegation).", False),
        ("Python errors: use for raising and catching.", False),
        ("Reference — use it for resume.", False),
        ("Covers X, use it for Y.", False),
        ("Commit messages\nUse for every commit.", False),
        ("Agents should use this for every review.", False),
        ("What to use for C++ errors.", False),
        ("Rules for the commit messages you use.", False),
    ],
)
def test_text_warnings_ask_the_description_when_the_skill_applies(
    description: str, warned: bool
) -> None:
    warnings = text_warnings(CONVENTION, CHECKED, description)
    assert warnings == (
        ["SKILL.md: say in the description when to use the skill"] if warned else []
    )


@pytest.mark.parametrize(
    "body",
    [
        "# Testing\n\nOwns tests.\n\n```a``` inline\n\n## Check\n\nok\n",
        "# Testing\n\nOwns tests.\n\n- ```sh\n  run it\n  ```\n\n## Check\n\nok\n",
        "# Testing\n\nOwns tests.\n\n<!--\n```\n-->\n\n## Check\n\nok\n",
        "# Testing\n\nOwns tests.\n\n- Open with `<!--`.\n\n## Check\n\n- Close `-->`.\n",
        "# T\n\nOwns tests.\n\nWrite <!-- in HTML.\n\n## Check\n\nClose with -->.\n",
        "# T\n\nOwns x. Note <!--\n```html\n<!-- n -->\n```\n\n## Check\n\n```sh\nrun\n```\n",
        "# T\n\nOwns x.\n\n- ```sh\n  run\n\n## Check\n\n```sh\nx\n```\n",
    ],
)
def test_text_problems_find_a_check_after_indent_or_inline_code(body: str) -> None:
    assert text_problems(CONVENTION, body, body, "python") == []


def test_text_problems_accept_a_check_with_closing_hashes() -> None:
    body = "# Testing\n\nOwns tests.\n\n## Check ##\n\nCheck the tests.\n"
    assert text_problems(CONVENTION, body, body, "python") == []


def test_harness_mentions_read_an_unclosed_list_fence_quickly() -> None:
    text = "1. ```sh\n" + "   run it\n" * 40 + "```\nTJ runs it.\n"
    started = time.monotonic()
    assert harness_mentions(text) == [43]
    assert time.monotonic() - started < 1
