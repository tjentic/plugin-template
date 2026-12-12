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
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError as RuamelError
from ruamel.yaml.nodes import MappingNode, SequenceNode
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
TRIGGER = re.compile(r"Use when (?!(?:some|any|no|every)thing\b)(?:\w+-)*\w+ing\b")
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


def _frontmatter_text(path: Path) -> tuple[str, list[str]]:
    """The YAML between a skill's `---` lines, and the lines after them."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = lines.index("---", 1)
    return "\n".join(lines[1:end]), lines[end + 1 :]


def frontmatter(path: Path) -> dict[str, object]:
    text, body = _frontmatter_text(path)
    fields = yaml.safe_load(text)
    if not isinstance(fields, dict) or not any(line.strip() for line in body):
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


def is_language_repository(catalog: Catalog, repository: str) -> bool:
    """A language's root plugin is the one the marketplace selects from file names."""
    return any(
        plugin.repository == repository and not plugin.path and plugin.match
        for plugin in catalog.plugins.values()
    )


def _written(path: Path) -> tuple[object, list[str]]:
    """The frontmatter as written, every scalar a string and no merge key expanded, and
    each key a mapping in it names twice, since readers differ on which value it keeps.
    The mapping keeps a repeated key's first value."""
    text = _frontmatter_text(path)[0]
    reader = YAML(typ="base", pure=True)
    reader.allow_duplicate_keys = True
    repeated: set[str] = set()
    nodes = [reader.compose(text)]
    while nodes:
        node = nodes.pop()
        if isinstance(node, MappingNode):
            keys = [str(key.value) for key, _ in node.value]
            repeated.update(key for key in keys if keys.count(key) > 1)
            nodes.extend(value for _, value in node.value)
        elif isinstance(node, SequenceNode):
            nodes.extend(node.value)
    return reader.load(text), sorted(repeated)


def _metadata_problems(path: Path, metadata: object) -> list[str]:
    """A skill's metadata, as written, may only mark it always-on, which puts its text in
    every agent's instructions where the agent's tooling reads the mark.

    The mark is the scalar `true` or `false`, plain or quoted: YAML 1.1 also reads `yes`
    and `on` as true, and a YAML 1.2 reader doesn't.
    """
    if not isinstance(metadata, dict):
        return [f"{path}: metadata is a mapping"]
    problems = []
    if extra := sorted(set(metadata) - {"always-on"}):
        problems.append(
            f"{path}: metadata holds only always-on, not " + ", ".join(extra)
        )
    if metadata.get("always-on", "false") not in ("true", "false"):
        problems.append(f"{path}: metadata.always-on is true or false")
    return problems


def skill_problems(root: Path, plugin: Path, namespace: str, skill: Skill) -> list[str]:
    path = skill.path
    try:
        fields = frontmatter(path)
    except ValueError as error:
        return [str(error)]
    problems: list[str] = []
    try:
        written, repeated = _written(path)
    except RuamelError as error:
        return [f"{path}: cannot read the frontmatter: {error}"]
    if repeated:
        problems.append(f"{path}: frontmatter repeats " + ", ".join(repeated))
    if not isinstance(written, dict):
        written = {}
    if extra := sorted(set(written) - {"name", "description", "metadata"}):
        problems.append(
            f"{path}: frontmatter holds only name, description and metadata, not "
            + ", ".join(extra)
        )
    if "metadata" in written:
        problems.extend(_metadata_problems(path, written["metadata"]))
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
