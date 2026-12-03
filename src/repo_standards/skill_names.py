"""Check the published identities of skills in a TJentic plugin."""

import argparse
import re
import shlex
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from marketplace.catalog import Catalog
from marketplace.errors import MarketplaceError
from tomlkit.exceptions import TOMLKitError

from repo_standards.cli import project_paths, update
from repo_standards.errors import RepoStandardsError
from repo_standards.plugin_layout import (
    CORE_CONVENTIONS,
    Skill,
    find_skills,
    manifest_problems,
    missing_core_conventions,
    plugin_roots,
    root_problems,
)
from repo_standards.plugins import published_catalog
from repo_standards.references import RECORDS, readme_problems, stale_references
from repo_standards.skill_text import FENCE, text_problems, text_warnings

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TEMPLATE = "template"
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")


class PluginCheckError(RepoStandardsError):
    """A plugin breaks the layout or skill rules; the message lists each one."""


@dataclass(frozen=True, slots=True)
class Report:
    """What a passing check found: each published skill, and what to improve."""

    identities: list[str]
    warnings: list[str]


@dataclass(slots=True)
class Findings:
    """The rules a plugin breaks, and what it could do better."""

    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def extend(self, other: Findings) -> None:
        self.problems.extend(other.problems)
        self.warnings.extend(other.warnings)


def split_skill(text: str, path: Path) -> tuple[dict[str, object], str]:
    """A `SKILL.md`'s frontmatter fields and its instructions."""
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = lines.index("---", 1)
    fields = yaml.safe_load("\n".join(lines[1:end]))
    body = "\n".join(lines[end + 1 :])
    if not isinstance(fields, dict) or not body.strip():
        raise ValueError(f"{path}: expected skill metadata and instructions")
    return fields, body


def pointers(root: Path, plugin: Path, skill: Path) -> list[str]:
    """List links from a skill to Markdown in its repository outside the plugin's skills/.

    A host loads only the skill's body and reads a linked file only if the model
    chooses to, so a rule kept elsewhere in the repository can be skipped.
    """
    text = FENCE.sub("", skill.read_text(encoding="utf-8"))
    found = []
    for target in LINK.findall(text):
        path = target.partition("#")[0]
        if not path or "://" in path or path.startswith("mailto:"):
            continue
        resolved = (skill.parent / path).resolve()
        if (
            resolved.is_relative_to(root.resolve())
            and not resolved.is_relative_to((plugin / "skills").resolve())
            and (resolved.suffix == ".md" or any(resolved.glob("*.md")))
        ):
            found.append(target)
    return found


def is_language_repository(catalog: Catalog, repository: str) -> bool:
    """A language's root plugin is the one the marketplace selects from file names."""
    return any(
        plugin.repository == repository and not plugin.path and plugin.match
        for plugin in catalog.plugins.values()
    )


def name_warnings(namespace: str, skills: Iterable[Skill]) -> list[str]:
    """Hyphenated names with no sibling they must be told apart from.

    A sibling shares a word with the name, as `code-style` does with
    `code-excerpts`, or the family prefix of `errors-carriers`. The core
    convention names are fixed for every language.
    """
    words = {skill.name: set(skill.name.split("-")) for skill in skills}
    return [
        f"{namespace}:{name}: use one plain word, or hyphenate only beside a "
        "sibling that one word can't tell apart"
        for name, parts in words.items()
        if len(parts) > 1
        and name not in CORE_CONVENTIONS
        and not any(
            parts & other for sibling, other in words.items() if sibling != name
        )
    ]


def skill_findings(root: Path, plugin: Path, namespace: str, skill: Skill) -> Findings:
    path = skill.path
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return Findings([f"{path}: save it as UTF-8"])
    try:
        fields, body = split_skill(text, path)
    except ValueError as error:
        return Findings([str(error)])
    problems: list[str] = []
    if extra := sorted(set(fields) - {"name", "description"}):
        problems.append(
            f"{path}: frontmatter holds only name and description, not "
            + ", ".join(extra)
        )
    if (
        fields.get("name") != skill.name
        or not SLUG.fullmatch(skill.name)
        or len(skill.name) > 64
    ):
        problems.append(f"{path}: use a valid skill name matching its directory")
    if f"-{namespace}-" in f"-{skill.name}-":
        problems.append(f"{namespace}:{skill.name} repeats the plugin namespace")
    description = fields.get("description")
    warnings: list[str] = []
    if not isinstance(description, str) or not description.strip():
        problems.append(f"{path}: describe when to use the skill")
    else:
        warnings.extend(text_warnings(skill, body, description))
    if linked := pointers(root, plugin, path):
        problems.append(
            f"{path}: put the rule in this skill instead of linking to "
            + ", ".join(linked)
        )
    problems.extend(text_problems(skill, text, body, namespace))
    return Findings(problems, warnings)


def plugin_findings(root: Path, plugin: Path) -> tuple[list[Skill], Findings]:
    """Every skill a plugin publishes, every rule it breaks and what to improve."""
    skills, problems = find_skills(plugin)
    findings = Findings(problems)
    if not skills:
        findings.problems.append(
            f"{plugin}: expected at least one skills/conventions/<name>/SKILL.md "
            "or skills/tasks/<name>/SKILL.md"
        )
    namespace = plugin.name
    findings.problems.extend(
        manifest_problems(plugin, namespace, sorted({s.kind for s in skills}))
    )
    for skill in skills:
        findings.extend(skill_findings(root, plugin, namespace, skill))
    for name in sorted({s.name for s in skills}):
        if len(same := [s.path for s in skills if s.name == name]) > 1:
            findings.problems.append(
                f"{namespace}:{name} is defined in {len(same)} places: "
                + ", ".join(str(path) for path in same)
            )
    findings.warnings.extend(name_warnings(namespace, skills))
    return skills, findings


def check(root: Path, repository: str, catalog: Catalog) -> Report:
    """Check every plugin under `plugins/`, and that the repository has no other."""
    namespace = repository.removesuffix("-standards")
    if repository == "plugin-template":
        namespace = TEMPLATE
    identities: list[str] = []
    published: dict[str, list[str]] = {}
    findings = Findings(root_problems(root))
    conventions = root / "standards" / "convention"
    if conventions.is_dir() and any(conventions.iterdir()):
        findings.problems.append(
            f"{conventions}: move each convention into the SKILL.md that applies it"
        )
    plugins = plugin_roots(root)
    if root / "plugins" / namespace not in plugins:
        findings.problems.append(
            f"{root / 'plugins' / namespace}: {repository} publishes the plugin "
            f"{namespace!r}, so it belongs here"
        )
    for plugin in plugins:
        skills, found = plugin_findings(root, plugin)
        findings.extend(found)
        identities.extend(f"{plugin.name}:{skill.name}" for skill in skills)
        published[plugin.name] = [skill.name for skill in skills]
        if (
            plugin.name == namespace
            and skills
            and is_language_repository(catalog, repository)
            and (missing := missing_core_conventions(skills))
        ):
            findings.warnings.append(
                f"{namespace} lacks the core conventions: " + ", ".join(missing)
            )
    findings.problems.extend(readme_problems(root / "README.md", published))
    markdown = [
        root / path
        for path in project_paths(root)
        if path.endswith(".md") and not path.startswith(f"{RECORDS}/")
    ]
    findings.problems.extend(stale_references(markdown, published))
    if findings.problems:
        # A file that isn't UTF-8 is met by more than one check; report it once.
        raise PluginCheckError("\n".join(dict.fromkeys(findings.problems)))
    return Report(identities, findings.warnings)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repository-name", help="GitHub repository name")
    parser.add_argument("--select", action="append", default=[])
    args = parser.parse_args()
    try:
        catalog = published_catalog()
        report = check(
            args.root, args.repository_name or args.root.resolve().name, catalog
        )
        for warning in report.warnings:
            print(f"warning: {warning}", file=sys.stderr)
        # A publisher selects the template, so its tasks load where skills are written.
        selected = list(dict.fromkeys([*args.select, TEMPLATE]))
        if not update(args.root.resolve(), catalog, selected, False):
            fix = ["repo-standards", "apply", str(args.root)]
            for entry in selected:
                fix.extend(["--select", entry])
            raise ValueError("Run " + shlex.join(fix))
    except (
        RepoStandardsError,
        MarketplaceError,
        OSError,
        ValueError,
        TypeError,
        TOMLKitError,
        subprocess.CalledProcessError,
        yaml.YAMLError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    print("\n".join(report.identities))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
