"""Check the text `template:new-skill` and `template:update-skill` write into a skill.

A convention opens with what it owns and ends with its checks, a description says
when the skill applies, and a generic plugin names no harness.
"""

import re

from repo_standards.plugin_layout import Skill

# A fenced code block, closed by a fence at least as long as its opener, and a
# backtick opener's line holds no other backtick. One opened on a list item's
# first line ends at a closer indented past its marker, before a line that isn't.
# An unclosed fence matches nothing, so its text is still checked.
FENCE_SOURCE = r"""
    ^(?P<lead>[ \t]*)
    (?: (?P<ticks>`{3,}+) (?![^\n]*`) .*? ^[ \t]* (?P=ticks) `* [ \t]*$
      | (?P<tildes>~{3,}+) .*? ^[ \t]* (?P=tildes) ~* [ \t]*$
      | (?:[-*+]|\d+[.)]) [ \t]+ (?P<item>`{3,}+(?![^\n]*`)|~{3,}+) [^\n]*
        (?:\n (?:(?P=lead)[ \t][^\n]*)?)*? \n(?P=lead)[ \t]+ (?P=item) [`~]* [ \t]*$ )
"""
FENCE = re.compile(FENCE_SOURCE, re.MULTILINE | re.DOTALL | re.VERBOSE)
# Code blocks and HTML comment blocks, whichever opens first, hold no rule text. A
# comment block opens a line, as Markdown reads it; `<!--` in prose hides nothing.
# Inline code, a backtick run closed by one as long, is matched too, so a fence
# marker written as code opens no block, but is kept.
HIDDEN = re.compile(
    rf"""(?P<span>(?<!`)(?P<run>`++)[^\n]+?(?<!`)(?P=run)(?!`))
       | ^[ ]{{0,3}}<!--(?:-?>|.*?-->) | {FENCE_SOURCE}""",
    re.MULTILINE | re.DOTALL | re.VERBOSE,
)
# A source runs to the end of its sentence, table cell, paragraph or list item.
SOURCE = re.compile(
    r"\bSources?:.*?(?=(?<!\.[a-z])(?<!\b(?:Dr|Mr|Ms|cf|vs))\.\s+\S|\||\n[ \t]*\n"
    r"|\n[ \t]*(?:[-*+>]|(?:#{1,6}|\d+\.)[ \t])|\Z)",
    re.DOTALL,
)
# TJentic, its predecessor TJ Agents and its `tj` command; a source may cite them.
HARNESS = re.compile(r"\bTJ(?:entic)?\b|`tj[ `]|\btj [a-z]")
SECTION = re.compile(r"^## (.*?)(?:[ \t]+#+)?[ \t]*$", re.MULTILINE)
# Any HTML comment, which never holds a skill's opening line.
COMMENT = re.compile(r"<!--(?:-?>|.*?-->)", re.DOTALL)
SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
# A line that opens a list item, quote or table row, which no underline can make
# a heading.
BLOCK = re.compile(r"(?:[-*+>|]|\d+[.)])(?:[ \t]|$)|\|")
WHEN = re.compile(r"\b(?:use|when|whenever|before|after|once)\b", re.IGNORECASE)

# The plugins whose purpose is one setting, as `template:plugin-scope` defines them.
# Every other plugin is generic: it loads wherever a project selects it.
SETTING_PLUGINS = frozenset({"company", "personal", "template", "work"})


def blank(text: str, pattern: re.Pattern[str]) -> str:
    """Replace each match with spaces, keeping its newlines so line numbers hold."""
    return pattern.sub(lambda match: re.sub(r"[^\n]", " ", match[0]), text)


def hide(text: str) -> str:
    """Blank code blocks and HTML comments, keeping inline code and line numbers."""
    return HIDDEN.sub(
        lambda match: match[0] if match["span"] else re.sub(r"[^\n]", " ", match[0]),
        text,
    )


def harness_mentions(text: str) -> list[int]:
    """Line numbers where rule text names TJentic, TJ Agents or `tj`.

    Code blocks, HTML comments and `Source:` citations are not rule text.
    """
    rules = blank(hide(text), SOURCE)
    return sorted(
        {rules.count("\n", 0, match.start()) + 1 for match in HARNESS.finditer(rules)}
    )


def ends_with_check(body: str) -> bool:
    """Whether the last section of a skill's instructions is `## Check`."""
    sections = SECTION.findall(hide(body))
    return bool(sections) and sections[-1] == "Check"


def opening(body: str) -> str:
    """The first line of the first paragraph that isn't a heading, ATX or setext."""
    paragraph: list[str] = []
    for line in blank(hide(body), COMMENT).splitlines():
        text = line.strip()
        if (
            SETEXT.fullmatch(line)
            and paragraph
            and not any(map(BLOCK.match, paragraph))
        ):
            paragraph = []  # the open paragraph was a title
        elif text and not text.startswith("#") and not SETEXT.fullmatch(line):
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
