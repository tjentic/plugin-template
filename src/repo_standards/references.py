"""Check that a publisher's Markdown names only skills its plugins publish.

`template:update-skill` moves, renames or removes a skill in one cutover: the
README table and every file that names the skill change with it.
"""

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from repo_standards.skill_text import FENCE, SOURCE, blank

IDENTITY = re.compile(
    r"(?<![\w@/.:-])/?([a-z][a-z0-9-]*):([a-z][a-z0-9]*(?:-[a-z0-9]+)*)(?![\w-])"
)
# A link to another site names another project's skill, such as a TJ Agents source.
EXTERNAL_LINK = re.compile(r"\[[^\]]*\]\(<?https?://[^)]*\)")
# Designs record decisions, including the names they replaced.
RECORDS = "designs"


def identities(text: str) -> list[tuple[str, str]]:
    """Every `plugin:skill` a text names as current: outside code, sources and links."""
    current = blank(blank(blank(text, FENCE), SOURCE), EXTERNAL_LINK)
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
        text = path.read_text(encoding="utf-8")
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


def readme_problems(readme: Path, published: Mapping[str, Iterable[str]]) -> list[str]:
    """Each skill missing from a README table that lists its plugin's skills."""
    if not readme.is_file():
        return []
    rows = "\n".join(
        line
        for line in readme.read_text(encoding="utf-8").splitlines()
        if line.lstrip().startswith("|")
    )
    listed = set(identities(rows))
    tabled = {plugin for plugin, _ in listed}
    return [
        f"{readme}: add a table row for {plugin}:{name}"
        for plugin, names in published.items()
        if plugin in tabled
        for name in sorted(names)
        if (plugin, name) not in listed
    ]
