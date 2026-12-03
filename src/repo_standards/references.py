"""Check that a publisher's Markdown names only skills its plugins publish.

`template:update-skill` moves, renames or removes a skill in one cutover: the
README table and every file that names the skill change with it.
"""

import re
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path

from marketplace.catalog import ORGANIZATION

from repo_standards.skill_text import FENCE, SOURCE, blank

NAME = r"/?([a-z][a-z0-9-]*):([a-z][a-z0-9]*(?:-[a-z0-9]+)*)"
IDENTITY = re.compile(rf"(?<![\w@/.:-]){NAME}(?![\w-])")
# Inline code that holds more than one skill name, such as `docker run rust:slim`.
CODE_SPAN = re.compile(rf"`(?!{NAME}`)[^`\n]+`")
# A link outside the organization names another project's skill, such as a TJ
# Agents source.
EXTERNAL_LINK = re.compile(
    rf"\[[^\]]*\]\(<?https?://(?!github\.com/{ORGANIZATION}/)[^)]*\)"
)
# Designs record decisions, including the names they replaced.
RECORDS = "designs"


def identities(text: str) -> list[tuple[str, str]]:
    """Every `plugin:skill` a text names as current.

    Code, sources and links to other projects are skipped.
    """
    current = text
    for pattern in (FENCE, CODE_SPAN, SOURCE, EXTERNAL_LINK):
        current = blank(current, pattern)
    return [(match[1], match[2]) for match in IDENTITY.finditer(current)]


def stale_references(
    files: Iterable[Path], published: Mapping[str, Iterable[str]]
) -> list[str]:
    """Each name of one of this repository's plugins' skills that it does not publish.

    `published` maps each of the repository's plugins to its skill names.
    """
    skills = {plugin: set(names) for plugin, names in published.items()}
    problems: list[str] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            problems.append(f"{path}: save it as UTF-8")
            continue
        stale = sorted(
            {
                f"{plugin}:{name}"
                for plugin, name in identities(text)
                if plugin in skills and name not in skills[plugin]
            }
        )
        problems.extend(
            f"{path}: {identity} is not a published skill; name its replacement"
            for identity in stale
        )
    return problems


def skill_rows(text: str) -> Iterator[str]:
    """The first cell of each row of each table whose header begins `| Skill |`."""
    in_skills_table = False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            in_skills_table = False
            continue
        cell = stripped.strip("|").split("|")[0].strip()
        if not in_skills_table:
            in_skills_table = cell == "Skill"
        elif not set(cell) <= set("-: "):
            yield cell


def readme_problems(readme: Path, published: Mapping[str, Iterable[str]]) -> list[str]:
    """Each skill missing from a README's skills table that lists its plugin."""
    if not readme.is_file():
        return []
    listed = {
        identity
        for cell in skill_rows(readme.read_text(encoding="utf-8"))
        for identity in identities(cell)
    }
    tabled = {plugin for plugin, _ in listed}
    return [
        f"{readme}: add a table row for {plugin}:{name}"
        for plugin, names in published.items()
        if plugin in tabled
        for name in sorted(names)
        if (plugin, name) not in listed
    ]
