"""Check the published identities of skills in a TJentic plugin."""

import argparse
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml
from marketplace.catalog import Catalog
from marketplace.errors import MarketplaceError
from tomlkit.exceptions import TOMLKitError

from repo_standards.cli import update
from repo_standards.errors import RepoStandardsError
from repo_standards.plugin_layout import (
    Skill,
    find_skills,
    manifest_problems,
    missing_core_conventions,
    plugin_roots,
    root_problems,
)
from repo_standards.plugins import published_catalog

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# A fence may open on a list item and sit indented; a closer may be longer.
FENCE = re.compile(
    r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(`{3,}|~{3,}).*?^[ \t]*\1[`~]*[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
# The action is an -ing word, after any hyphenated prefix such as e2e- or CI-,
# with a lowercase vowel before the ing or an acronym such as SSH, and isn't
# something, anything, nothing or everything in any case.
TRIGGER = re.compile(
    r"Use when (?!(?i:(?:some|any|no|every)thing)\b)"
    r"(?:[A-Za-z0-9]+-)*(?:[A-Za-z]*[aeiouy][a-z]*|[A-Z]{2,}[a-z]*)ing\b"
)
# Claude Code drops descriptions when its skill listing outgrows its budget.
DESCRIPTION_LIMIT = 250
TEMPLATE = "template"


class PluginCheckError(RepoStandardsError):
    """A plugin breaks the layout or skill rules; the message lists each one."""


@dataclass(frozen=True, slots=True)
class Report:
    """What a passing check found: each published skill, and what to improve."""

    identities: list[str]
    warnings: list[str]


def frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = lines.index("---", 1)
    # The blank first line keeps YAML's line numbers equal to the file's.
    source = "\n".join(["", *lines[1:end]])
    try:
        fields = yaml.safe_load(source)
    except yaml.reader.ReaderError as error:
        reason = str(error).partition("\n")[0]
        line = source.count("\n", 0, error.position) + 1
        raise ValueError(
            f"{path}: frontmatter is not valid YAML: {reason} on line {line}"
        ) from error
    if not isinstance(fields, dict) or not any(
        line.strip() for line in lines[end + 1 :]
    ):
        raise ValueError(f"{path}: expected skill metadata and instructions")
    return fields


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


def description_problems(path: Path, description: str) -> list[str]:
    """Rules broken by a description, the text a host matches to load the skill."""
    problems = []
    description = description.strip()
    if not TRIGGER.match(description):
        problems.append(
            f"{path}: start the description with 'Use when' and the agent's "
            "action, such as 'Use when writing'"
        )
    if len(description) > DESCRIPTION_LIMIT:
        problems.append(
            f"{path}: shorten the description to {DESCRIPTION_LIMIT} characters, "
            f"from {len(description)}"
        )
    return problems


def _yaml_problem(error: yaml.MarkedYAMLError) -> str:
    """Each part of a YAML error with its line in the SKILL.md, on one line."""
    parts = [
        f"{text} on line {mark.line + 1}" if mark else text
        for text, mark in (
            (error.context, error.context_mark),
            (error.problem, error.problem_mark),
        )
        if text
    ]
    return ", ".join(parts)


def is_language_repository(catalog: Catalog, repository: str) -> bool:
    """A language's root plugin is the one the marketplace selects from file names."""
    return any(
        plugin.repository == repository and not plugin.path and plugin.match
        for plugin in catalog.plugins.values()
    )


def skill_problems(root: Path, plugin: Path, namespace: str, skill: Skill) -> list[str]:
    path = skill.path
    try:
        fields = frontmatter(path)
    except ValueError as error:
        return [str(error)]
    except yaml.MarkedYAMLError as error:
        return [f"{path}: frontmatter is not valid YAML: {_yaml_problem(error)}"]
    except yaml.YAMLError as error:
        reason = str(error).partition("\n")[0]
        return [f"{path}: frontmatter is not valid YAML: {reason}"]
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
    if not isinstance(description, str) or not description.strip():
        problems.append(f"{path}: describe when to use the skill")
    else:
        problems.extend(description_problems(path, description))
    if linked := pointers(root, plugin, path):
        problems.append(
            f"{path}: put the rule in this skill instead of linking to "
            + ", ".join(linked)
        )
    return problems


def plugin_problems(root: Path, plugin: Path) -> tuple[list[Skill], list[str]]:
    """Every skill a plugin publishes and every rule it breaks."""
    skills, problems = find_skills(plugin)
    if not skills:
        problems.append(
            f"{plugin}: expected at least one skills/conventions/<name>/SKILL.md "
            "or skills/tasks/<name>/SKILL.md"
        )
    namespace = plugin.name
    problems.extend(
        manifest_problems(plugin, namespace, sorted({s.kind for s in skills}))
    )
    for skill in skills:
        problems.extend(skill_problems(root, plugin, namespace, skill))
    for name in sorted({s.name for s in skills}):
        if len(same := [s.path for s in skills if s.name == name]) > 1:
            problems.append(
                f"{namespace}:{name} is defined in {len(same)} places: "
                + ", ".join(str(path) for path in same)
            )
    return skills, problems


def check(root: Path, repository: str, catalog: Catalog) -> Report:
    """Check every plugin under `plugins/`, and that the repository has no other."""
    namespace = repository.removesuffix("-standards")
    if repository == "plugin-template":
        namespace = TEMPLATE
    identities: list[str] = []
    warnings: list[str] = []
    problems = root_problems(root)
    conventions = root / "standards" / "convention"
    if conventions.is_dir() and any(conventions.iterdir()):
        problems.append(
            f"{conventions}: move each convention into the SKILL.md that applies it"
        )
    plugins = plugin_roots(root)
    if root / "plugins" / namespace not in plugins:
        problems.append(
            f"{root / 'plugins' / namespace}: {repository} publishes the plugin "
            f"{namespace!r}, so it belongs here"
        )
    for plugin in plugins:
        skills, found = plugin_problems(root, plugin)
        problems.extend(found)
        identities.extend(f"{plugin.name}:{skill.name}" for skill in skills)
        if (
            plugin.name == namespace
            and skills
            and is_language_repository(catalog, repository)
            and (missing := missing_core_conventions(skills))
        ):
            warnings.append(
                f"{namespace} lacks the core conventions: " + ", ".join(missing)
            )
    if problems:
        raise PluginCheckError("\n".join(problems))
    return Report(identities, warnings)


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
