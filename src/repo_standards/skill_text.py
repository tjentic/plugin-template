"""Check the text `template:new-skill` and `template:update-skill` write into a skill.

A convention opens with what it owns and ends with its checks, a description says
when the skill applies, and a generic plugin names no harness.
"""

import re

from repo_standards.plugin_layout import Skill

FENCE = re.compile(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", re.MULTILINE | re.DOTALL)
# A source runs to the end of its sentence, table cell, paragraph or list item.
SOURCE = re.compile(
    r"\bSources?:.*?(?=\.\s|\||\n[ \t]*\n|\n[ \t]*(?:[-*+]|\d+\.)[ \t]|\Z)",
    re.DOTALL,
)
# TJentic and its `tj` command. TJ Agents, its retired predecessor, may be cited.
HARNESS = re.compile(r"\bTJ(?:entic)?\b(?!\s+Agents\b)|`tj[ `]|\btj [a-z]")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
CHECK = re.compile(r"^## Check[ \t]*$", re.MULTILINE)
WHEN = re.compile(r"\b(?:use|when|whenever|before|after|while|once)\b", re.IGNORECASE)

# The plugins whose purpose is one setting, as `template:plugin-scope` defines them.
# Every other plugin is generic: it loads wherever a project selects it.
SETTING_PLUGINS = frozenset({"company", "personal", "template", "work"})


def blank(text: str, pattern: re.Pattern[str]) -> str:
    """Replace each match with spaces, keeping its newlines so line numbers hold."""
    return pattern.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)


def harness_mentions(text: str) -> list[int]:
    """Line numbers where rule text names TJentic, outside code blocks and sources."""
    rules = blank(blank(text, FENCE), SOURCE)
    return sorted(
        {rules.count("\n", 0, match.start()) + 1 for match in HARNESS.finditer(rules)}
    )


def opening(body: str) -> str:
    """The first line of text after the title."""
    for line in blank(blank(body, FENCE), COMMENT).splitlines():
        if (text := line.strip()) and not text.startswith("#"):
            return text
    return ""


def text_problems(skill: Skill, text: str, body: str, plugin: str) -> list[str]:
    """Rules a skill's text breaks; `text` is the whole file and `body` its instructions."""
    problems = []
    if skill.kind == "conventions":
        if not opening(body).startswith("Owns "):
            problems.append(
                f"{skill.path}: open the convention with `Owns …`, what it governs"
            )
        if not CHECK.search(blank(body, FENCE)):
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
    if skill.kind == "tasks" and not CHECK.search(blank(body, FENCE)):
        warnings.append(f"{skill.path}: end the task with a `## Check`")
    if not WHEN.search(description):
        warnings.append(f"{skill.path}: say in the description when to use the skill")
    return warnings
