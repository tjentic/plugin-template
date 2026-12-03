"""Check the text `template:new-skill` and `template:update-skill` write into a skill.

A convention opens with what it owns and ends with its checks, a description says
when the skill applies, and a generic plugin names no harness.
"""

import re

from repo_standards.plugin_layout import Skill

# A fenced code block, closed by a fence at least as long as its opener. A closed
# block may sit indented in a list; an unclosed one, indented at most three spaces,
# runs to the end of the text. A backtick opener's line holds no other backtick.
FENCE = re.compile(
    r"""
    ^(?:
        [ \t]* (`{3,}+) (?![^\n]*`) .*? ^[ \t]* \1 `* [ \t]*$
      | [ \t]* (~{3,}+) .*? ^[ \t]* \2 ~* [ \t]*$
      | [ ]{0,3} `{3,}+ (?![^\n]*`) .*\Z
      | [ ]{0,3} ~{3,}+ .*\Z
    )
    """,
    re.MULTILINE | re.DOTALL | re.VERBOSE,
)
# A source runs to the end of its sentence, table cell, paragraph or list item.
SOURCE = re.compile(
    r"\bSources?:.*?(?=(?<!\.[a-z])\.\s+\S|\||\n[ \t]*\n"
    r"|\n[ \t]*(?:[-*+#>]|\d+\.)|\Z)",
    re.DOTALL,
)
# TJentic, its predecessor TJ Agents and its `tj` command; a source may cite them.
HARNESS = re.compile(r"\bTJ(?:entic)?\b|`tj[ `]|\btj [a-z]")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
SECTION = re.compile(r"^ {0,3}## (.*?)(?:[ \t]+#+)?[ \t]*$", re.MULTILINE)
SETEXT = re.compile(r"^[ \t]*(?:=+|-+)[ \t]*$")
WHEN = re.compile(r"^Use\b|\b(?:when|whenever|before|after|once)\b", re.IGNORECASE)

# The plugins whose purpose is one setting, as `template:plugin-scope` defines them.
# Every other plugin is generic: it loads wherever a project selects it.
SETTING_PLUGINS = frozenset({"company", "personal", "template", "work"})


def blank(text: str, pattern: re.Pattern[str]) -> str:
    """Replace each match with spaces, keeping its newlines so line numbers hold."""
    return pattern.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)


def harness_mentions(text: str) -> list[int]:
    """Line numbers where rule text names TJentic, outside code blocks and sources."""
    rules = blank(blank(blank(text, FENCE), COMMENT), SOURCE)
    return sorted(
        {rules.count("\n", 0, match.start()) + 1 for match in HARNESS.finditer(rules)}
    )


def ends_with_check(body: str) -> bool:
    """Whether the last section of a skill's instructions is `## Check`."""
    sections = SECTION.findall(blank(blank(body, FENCE), COMMENT))
    return bool(sections) and sections[-1] == "Check"


def opening(body: str) -> str:
    """The first line of the first paragraph that isn't a heading, ATX or setext."""
    paragraph: list[str] = []
    for line in blank(blank(body, FENCE), COMMENT).splitlines():
        text = line.strip()
        if SETEXT.fullmatch(line):
            paragraph = []
        elif text and not text.startswith("#"):
            paragraph.append(text)
        elif paragraph:
            return paragraph[0]
    return paragraph[0] if paragraph else ""


def text_problems(skill: Skill, text: str, body: str, plugin: str) -> list[str]:
    """Rules a skill's text breaks; `text` is the whole file and `body` its instructions."""
    problems = []
    if skill.kind == "conventions":
        if not opening(body).startswith("Owns "):
            problems.append(
                f"{skill.path}: open the convention with `Owns …`, what it governs"
            )
        if not ends_with_check(body):
            problems.append(f"{skill.path}: end the convention with a `## Check`")
    if plugin not in SETTING_PLUGINS and (lines := harness_mentions(text)):
        problems.append(
            f"{skill.path}: {plugin} is a generic plugin, so its rules name no "
            "harness; lines " + ", ".join(map(str, lines))
        )
    return problems


def text_warnings(skill: Skill, body: str, description: str) -> list[str]:
    """What a skill's text could do better, where judgement remains."""
    warnings = []
    if skill.kind == "tasks" and not ends_with_check(body):
        warnings.append(f"{skill.path}: end the task with a `## Check`")
    if not WHEN.search(description):
        warnings.append(f"{skill.path}: say in the description when to use the skill")
    return warnings
