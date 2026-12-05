"""Bring a standards publisher to the template's shape, and find where one differs.

Every publisher shares this shape: a `skills.yml` workflow that runs this
template's action at a pinned commit, Renovate's tjentic preset, `AGENTS.md`
with a `CLAUDE.md` that only imports it, and client settings that select
`template` and `python`.
"""

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml
from marketplace.errors import MarketplaceError
from tomlkit.exceptions import TOMLKitError

from repo_standards.cli import update, write
from repo_standards.errors import RepoStandardsError

WORKFLOW = ".github/workflows/skills.yml"
RENOVATE = "renovate.json"
RENOVATE_PRESET = "github>tjentic/renovate-config"
RENOVATE_SCHEMA = "https://docs.renovatebot.com/renovate-schema.json"
AGENTS = "AGENTS.md"
CLAUDE = "CLAUDE.md"
CLAUDE_TEXT = "@AGENTS.md\n"
ACTION = "tjentic/plugin-template"
TEMPLATE_REPOSITORY = "plugin-template"
# The template's tasks write a publisher's skills, and every publisher runs
# Python checks such as check_skills.py.
REQUIRED_PLUGINS = ("template", "python")
COMMIT = re.compile(r"[0-9a-f]{40}")
PINNED = re.compile(r"@[0-9a-f]{40}\b")
PLUGIN_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PLACEHOLDER = "TEMPLATE_COMMIT"
# Stands in for a commit when only the workflow's other text is compared.
ANY_COMMIT = "0" * 40


class PublisherError(RepoStandardsError):
    """A publisher's files need a person's judgement before setup can finish."""


@dataclass(frozen=True, slots=True)
class Plan:
    """The shape files that differ, each with its fixed text, and the plugins to select."""

    files: dict[str, str]
    plugins: tuple[str, ...]


def read(path: Path) -> str | None:
    if path.is_symlink():
        raise PublisherError(f"{path}: expected a file, not a link")
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def mapping(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def workflow_settings(path: Path, text: str) -> tuple[str | None, list[str]]:
    """The template commit a `skills.yml` pins and the plugins it selects."""
    jobs = mapping(mapping(yaml.safe_load(text)).get("jobs"))
    if extra := sorted(set(jobs) - {"skills"}):
        raise PublisherError(
            f"{path}: move the jobs {', '.join(extra)} to another workflow, such as "
            "ci.yml, and keep their names, since rulesets require them; this file "
            "holds only the template's skills job"
        )
    steps = mapping(jobs.get("skills")).get("steps")
    for step in steps if isinstance(steps, list) else []:
        uses = mapping(step).get("uses")
        if isinstance(uses, str) and uses.startswith(f"{ACTION}@"):
            commit = uses.partition("@")[2]
            choices = mapping(mapping(step).get("with")).get("select", "")
            return (
                commit if COMMIT.fullmatch(commit) else None,
                str(choices).split(),
            )
    return None, []


def workflow_text(commit: str, plugins: Iterable[str]) -> str:
    """The template's `skills.yml`, at `commit`, selecting `plugins` beyond the required."""
    text = (
        files(__package__)
        .joinpath("workflow-templates/skills.yml")
        .read_text(encoding="utf-8")
        .replace(PLACEHOLDER, commit)
    )
    choices = [name for name in plugins if name not in REQUIRED_PLUGINS]
    if bad := [name for name in choices if not PLUGIN_NAME.fullmatch(name)]:
        raise PublisherError(f"Not plugin names: {', '.join(bad)}")
    if choices:
        text += "        with:\n          select: |\n"
        text += "".join(f"            {name}\n" for name in choices)
    return text


def renovate_text(current: str | None) -> str | None:
    """The fixed `renovate.json`, or None when it already extends the preset."""
    if current is None:
        data: dict[str, Any] = {"$schema": RENOVATE_SCHEMA, "extends": []}
    else:
        data = json.loads(current)
        if not isinstance(data, dict) or not isinstance(
            data.setdefault("extends", []), list
        ):
            raise PublisherError(f"{RENOVATE}: expected an object with an extends list")
    if RENOVATE_PRESET in data["extends"]:
        return None
    data["extends"].insert(0, RENOVATE_PRESET)
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def instruction_files(root: Path) -> dict[str, str]:
    """Make `CLAUDE.md` only import `AGENTS.md`, moving its text there if it is alone."""
    agents = read(root / AGENTS)
    claude = read(root / CLAUDE)
    changes = {}
    if claude != CLAUDE_TEXT:
        own = (claude or "").strip()
        if own and own != CLAUDE_TEXT.strip():
            if (agents or "").strip():
                raise PublisherError(
                    f"{root / CLAUDE}: merge its instructions into {AGENTS}, "
                    "then run setup again"
                )
            agents = changes[AGENTS] = own + "\n"
        changes[CLAUDE] = CLAUDE_TEXT
    if not (agents or "").strip():
        raise PublisherError(
            f"{root / AGENTS}: write the repository's contributor instructions"
        )
    return changes


def plan(
    root: Path, repository: str, commit: str | None, plugins: Iterable[str] = ()
) -> Plan:
    """Each shape file that differs from the template's, and the plugins to select.

    With `commit`, the workflow runs the template at that commit. Without one, as
    in CI, any pinned commits pass, since Renovate moves them, and the rest of the
    workflow must match.
    """
    changes = instruction_files(root)
    if (renovate := renovate_text(read(root / RENOVATE))) is not None:
        changes[RENOVATE] = renovate
    choices = list(plugins)
    # The template runs its own action from its checkout, not at a pin.
    if repository != TEMPLATE_REPOSITORY:
        path = root / WORKFLOW
        current = read(path)
        pinned, selected = (
            (None, []) if current is None else workflow_settings(path, current)
        )
        choices = [*selected, *choices]
        desired = workflow_text(commit or pinned or ANY_COMMIT, dict.fromkeys(choices))
        if commit is not None:
            same = current == desired
        else:
            same = current is not None and PINNED.sub("@", current) == PINNED.sub(
                "@", desired
            )
        if not same:
            changes[WORKFLOW] = desired
    return Plan(changes, tuple(dict.fromkeys([*choices, *REQUIRED_PLUGINS])))


def apply(
    root: Path, repository: str, commit: str, plugins: Iterable[str] = ()
) -> None:
    """Write each shape file that differs, then select the plugins."""
    found = plan(root, repository, commit, plugins)
    for relative, text in found.files.items():
        print(f"Updating {relative}")
        write(root / relative, text)
    update(root, None, list(found.plugins), apply=True)


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def template_commit(template: Path) -> str:
    """The template checkout's commit, which must be its remote's current `main`."""
    git(template, "fetch", "--quiet", "origin", "main")
    if git(template, "status", "--porcelain"):
        raise PublisherError(
            f"{template}: commit or discard local changes, so the pin names a "
            "published commit"
        )
    head = git(template, "rev-parse", "HEAD")
    main = git(template, "rev-parse", "FETCH_HEAD")
    if head != main:
        raise PublisherError(
            f"{template}: check out origin/main ({main}), so the publisher pins "
            "the current template"
        )
    return head


def repository_name(root: Path) -> str:
    """The repository's name on GitHub, from its origin, else its folder's name."""
    try:
        url = git(root, "remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        return root.name
    return url.rstrip("/").removesuffix(".git").rpartition("/")[2] or root.name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="the publisher repository")
    parser.add_argument(
        "--template", type=Path, required=True, help="this template's checkout"
    )
    parser.add_argument(
        "--select",
        action="append",
        default=[],
        metavar="PLUGIN",
        help="also select a plugin that file detection can't find",
    )
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        commit = template_commit(args.template.resolve(strict=True))
        apply(root, repository_name(root), commit, args.select)
    except (
        RepoStandardsError,
        MarketplaceError,
        ValueError,
        TypeError,
        OSError,
        TOMLKitError,
        yaml.YAMLError,
        subprocess.CalledProcessError,
    ) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
