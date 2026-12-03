"""Check where a plugin keeps its skills and that both clients' manifests list them.

Every plugin lives at `plugins/<plugin>/`, so a skill has one path shape in every
repository. Claude Code ignores nested skill folders unless the manifest lists
them, and Codex reads only the listed folders once the manifest has a `skills`
field. So a skill lives in one of two folders, and both manifests name every
folder the plugin uses.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from repo_standards.errors import RepoStandardsError

KINDS = ("conventions", "tasks")
CLAUDE_MANIFEST = ".claude-plugin/plugin.json"
CODEX_MANIFEST = ".codex-plugin/plugin.json"
MANIFESTS = (CLAUDE_MANIFEST, CODEX_MANIFEST)

# Every language repository publishes a convention for each of these subjects.
CORE_CONVENTIONS = (
    "code-style",
    "naming",
    "project-layout",
    "domain-design",
    "error-handling",
    "testing",
    "toolchain",
    "dependency-selection",
)


class ManifestError(RepoStandardsError):
    """A plugin manifest is missing or unreadable."""


@dataclass(frozen=True, slots=True)
class Skill:
    """A `SKILL.md` in one of the two skill folders."""

    path: Path
    kind: str
    name: str


@dataclass(frozen=True, slots=True)
class Manifest:
    """A client's plugin manifest: its published name, description and skill folders."""

    path: Path
    name: object
    description: object
    skill_folders: frozenset[str]


def plugin_roots(root: Path) -> list[Path]:
    """Each plugin of a repository, every one under `plugins/<plugin>/`."""
    plugins = root / "plugins"
    if not plugins.is_dir():
        return []
    return sorted(folder for folder in plugins.iterdir() if folder.is_dir())


def root_problems(root: Path) -> list[str]:
    """Rules broken by a plugin or skill kept at the repository root."""
    problems = [
        f"{root / manifest}: move the plugin to plugins/<plugin>/"
        for manifest in MANIFESTS
        if (root / manifest).exists()
    ]
    problems.extend(
        f"{path}: move it to plugins/<plugin>/skills/<kind>/<name>/SKILL.md"
        for path in sorted((root / "skills").rglob("SKILL.md"))
    )
    return problems


def find_skills(plugin: Path) -> tuple[list[Skill], list[str]]:
    """Split a plugin's `SKILL.md` files into well-placed skills and problems."""
    skills_dir = plugin / "skills"
    skills = []
    problems = []
    for path in sorted(skills_dir.rglob("SKILL.md")):
        parts = path.relative_to(skills_dir).parts
        if len(parts) == 3 and parts[0] in KINDS:
            skills.append(Skill(path, parts[0], parts[1]))
        else:
            problems.append(
                f"{path}: move it to skills/conventions/<name>/SKILL.md "
                "or skills/tasks/<name>/SKILL.md"
            )
    return skills, problems


def folders(entries: object) -> frozenset[str]:
    """Normalize a manifest's `skills` field, a path or a list of paths."""
    if entries is None:
        return frozenset()
    listed = [entries] if isinstance(entries, str) else entries
    if not isinstance(listed, list) or not all(isinstance(e, str) for e in listed):
        raise ValueError("expected `skills` to be a path or a list of paths")
    return frozenset(PurePosixPath(entry).as_posix() for entry in listed)


def read_manifest(path: Path) -> Manifest:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ManifestError(f"{path}: missing plugin manifest") from None
    except json.JSONDecodeError as error:
        raise ManifestError(f"{path}: invalid JSON: {error}") from error
    if not isinstance(data, dict):
        raise ManifestError(f"{path}: expected a plugin manifest")
    try:
        listed = folders(data.get("skills"))
    except ValueError as error:
        raise ManifestError(f"{path}: {error}") from error
    return Manifest(path, data.get("name"), data.get("description"), listed)


def manifest_problems(plugin: Path, namespace: str, kinds: Iterable[str]) -> list[str]:
    """Check both manifests agree on name and description and list each of `kinds`."""
    problems = []
    manifests = []
    for relative in MANIFESTS:
        try:
            manifest = read_manifest(plugin / relative)
        except ManifestError as error:
            problems.append(str(error))
            continue
        manifests.append(manifest)
        if manifest.name != namespace:
            problems.append(
                f"{manifest.path}: expected plugin namespace {namespace!r}, "
                f"found {manifest.name!r}"
            )
        problems.extend(
            f"{manifest.path}: list ./skills/{kind}/ in `skills`"
            for kind in kinds
            if f"skills/{kind}" not in manifest.skill_folders
        )
    if any(m.description != manifests[0].description for m in manifests):
        problems.append(
            f"{plugin}: give both manifests the same description: "
            + ", ".join(str(manifest.path) for manifest in manifests)
        )
    return problems


def missing_core_conventions(skills: Iterable[Skill]) -> list[str]:
    present = {skill.name for skill in skills if skill.kind == "conventions"}
    return [name for name in CORE_CONVENTIONS if name not in present]
