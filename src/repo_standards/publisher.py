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
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml
from marketplace.catalog import Catalog
from marketplace.errors import MarketplaceError
from tomlkit.exceptions import TOMLKitError

from repo_standards.cli import planned_updates, setup_lock, write
from repo_standards.errors import RepoStandardsError
from repo_standards.plugins import published_catalog

WORKFLOW = ".github/workflows/skills.yml"
RENOVATE = "renovate.json"
# Renovate reads the first of these it finds, so a second one would hide the other.
RENOVATE_ELSEWHERE = (
    "renovate.json5",
    ".github/renovate.json",
    ".github/renovate.json5",
    ".gitlab/renovate.json",
    ".gitlab/renovate.json5",
    ".renovaterc",
    ".renovaterc.json",
    ".renovaterc.json5",
)
RENOVATE_PRESET = "github>tjentic/renovate-config"
RENOVATE_SCHEMA = "https://docs.renovatebot.com/renovate-schema.json"
AGENTS = "AGENTS.md"
CLAUDE = "CLAUDE.md"
IMPORT = "@AGENTS.md"
ACTION = "tjentic/plugin-template"
CHECKOUT = "actions/checkout"
# The inputs each step of the template's job may carry; setup keeps no others.
STEP_INPUTS = {CHECKOUT: {"persist-credentials"}, ACTION: {"select"}}
TEMPLATE_REPOSITORY = "plugin-template"
# The template's tasks write a publisher's skills, and every publisher runs
# Python checks such as check_skills.py.
REQUIRED_PLUGINS = ("template", "python")
COMMIT = re.compile(r"[0-9a-f]{40}")
USES = re.compile(r"(?P<lead>uses: )(?P<action>[^@\s]+)@(?P<ref>\S+)")
PLUGIN_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PLACEHOLDER = "TEMPLATE_COMMIT"
# Stands in for the template commit of a workflow that pins none.
NO_COMMIT = "0" * 40


class PublisherError(RepoStandardsError):
    """A publisher's files need a person's judgement before setup can finish."""


@dataclass(frozen=True, slots=True)
class Plan:
    """The shape files that differ, each with its fixed text, and the plugins to select."""

    files: dict[str, str]
    plugins: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class _Workflow:
    """What a publisher's `skills.yml` carries over: its action pins and plugins."""

    pins: Mapping[str, str]
    plugins: tuple[str, ...]

    @classmethod
    def read(cls, path: Path, text: str) -> _Workflow:
        """Read a `skills.yml`, refusing anything setup would drop."""
        try:
            document = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise PublisherError(f"{path}: invalid YAML: {error}") from error
        jobs = _mapping(_mapping(document).get("jobs"))
        if extra := sorted(set(jobs) - {"skills"}):
            raise PublisherError(
                f"{path}: move the jobs {', '.join(extra)} to another workflow, "
                "such as ci.yml, and keep their names, since rulesets require them; "
                "this file holds only the template's skills job"
            )
        steps = _mapping(jobs.get("skills")).get("steps")
        pins: dict[str, str] = {}
        plugins: list[str] = []
        for step in steps if isinstance(steps, list) else []:
            fields = _mapping(step)
            uses = fields.get("uses")
            action, _, ref = uses.partition("@") if isinstance(uses, str) else ("",) * 3
            inputs = _mapping(fields.get("with"))
            if (
                action not in STEP_INPUTS
                or set(fields) - {"uses", "with"}
                or set(inputs) - STEP_INPUTS[action]
            ):
                raise PublisherError(
                    f"{path}: move the step {step!r} to another workflow, such as "
                    "ci.yml; the skills job runs only checkout and the template's "
                    "action"
                )
            if COMMIT.fullmatch(ref):
                pins[action] = ref
            if action == ACTION:
                plugins.extend(str(inputs.get("select", "")).split())
        return cls(pins, tuple(plugins))

    def text(self, commit: str, plugins: Iterable[str]) -> str:
        """The template's `skills.yml` at `commit`, keeping this file's other pins."""
        template = (
            files(__package__)
            .joinpath("workflow-templates/skills.yml")
            .read_text(encoding="utf-8")
            .replace(PLACEHOLDER, commit)
        )
        rendered = USES.sub(
            lambda use: (
                f"{use['lead']}{use['action']}@{self.pins[use['action']]}"
                if use["action"] != ACTION and use["action"] in self.pins
                else use[0]
            ),
            template,
        )
        choices = [
            name for name in dict.fromkeys(plugins) if name not in REQUIRED_PLUGINS
        ]
        if bad := [name for name in choices if not PLUGIN_NAME.fullmatch(name)]:
            raise PublisherError(f"Not plugin names: {', '.join(bad)}")
        if choices:
            rendered += "        with:\n          select: |\n"
            rendered += "".join(f"            {name}\n" for name in choices)
        return rendered


def _read(root: Path, relative: str) -> str | None:
    path = root / relative
    if any(
        part.is_symlink() for part in (path, *path.parents) if part.is_relative_to(root)
    ):
        raise PublisherError(f"{path}: expected a file in the repository, not a link")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None
    else:
        return text


def _mapping(value: object) -> dict[str, Any]:
    """A YAML mapping, or an empty one for any other value."""
    return value if isinstance(value, dict) else {}


def _other_checks(root: Path) -> list[Path]:
    """Workflows other than `skills.yml` that run the template's action."""
    folder = root / WORKFLOW
    return [
        path
        for path in sorted(folder.parent.glob("*.y*ml"))
        if path.name != folder.name
        and re.search(rf"uses:\s*{re.escape(ACTION)}[@/]", path.read_text("utf-8"))
    ]


def _renovate_text(root: Path) -> str | None:
    """The fixed `renovate.json`, or None when it already extends the preset."""
    if elsewhere := [name for name in RENOVATE_ELSEWHERE if (root / name).exists()]:
        raise PublisherError(
            f"{root}: move the Renovate settings in {', '.join(elsewhere)} into "
            f"{RENOVATE}, then run setup again"
        )
    current = _read(root, RENOVATE)
    if current is None:
        data: dict[str, Any] = {"$schema": RENOVATE_SCHEMA, "extends": []}
    else:
        try:
            data = json.loads(current)
        except json.JSONDecodeError as error:
            raise PublisherError(f"{root / RENOVATE}: invalid JSON: {error}") from error
        if not isinstance(data, dict) or not isinstance(
            data.setdefault("extends", []), list
        ):
            raise PublisherError(
                f"{root / RENOVATE}: expected an object with an extends list"
            )
    if RENOVATE_PRESET in data["extends"]:
        return None
    data["extends"].insert(0, RENOVATE_PRESET)
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _instruction_files(root: Path) -> dict[str, str]:
    """Make `CLAUDE.md` only import `AGENTS.md`, moving its text there if it is alone."""
    agents = _read(root, AGENTS)
    claude = _read(root, CLAUDE)
    changes = {}
    if claude != IMPORT + "\n":
        own = "\n".join(
            line for line in (claude or "").splitlines() if line.strip() != IMPORT
        ).strip()
        if own:
            if (agents or "").strip():
                raise PublisherError(
                    f"{root / CLAUDE}: merge its instructions into {AGENTS}, "
                    "then run setup again"
                )
            agents = changes[AGENTS] = own + "\n"
        changes[CLAUDE] = IMPORT + "\n"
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
    in CI, the workflow's own template commit stands, since Renovate moves it.
    Other actions keep the commits the publisher pins.
    """
    changes = _instruction_files(root)
    if (renovate := _renovate_text(root)) is not None:
        changes[RENOVATE] = renovate
    choices = list(plugins)
    # The template runs its own action from its checkout, not at a pin.
    if repository != TEMPLATE_REPOSITORY:
        if others := _other_checks(root):
            raise PublisherError(
                "Run the template's action only from skills.yml; remove it from "
                + ", ".join(map(str, others))
                + ", carrying any select input into skills.yml"
            )
        path = root / WORKFLOW
        current = _read(root, WORKFLOW)
        found = _Workflow({}, ()) if current is None else _Workflow.read(path, current)
        choices = [*found.plugins, *choices]
        pinned = commit or found.pins.get(ACTION, NO_COMMIT)
        if (desired := found.text(pinned, choices)) != current:
            changes[WORKFLOW] = desired
    return Plan(changes, tuple(dict.fromkeys([*choices, *REQUIRED_PLUGINS])))


def apply(
    root: Path,
    repository: str,
    commit: str,
    plugins: Iterable[str] = (),
    catalog: Catalog | None = None,
) -> None:
    """Write each shape file that differs and select the plugins, or change nothing."""
    catalog = published_catalog() if catalog is None else catalog
    with setup_lock(root):
        found = plan(root, repository, commit, plugins)
        # Rendering the settings first rejects unknown plugins before any write.
        try:
            settings = planned_updates(root, catalog, list(found.plugins))
        # The settings code reports an unreadable settings file this way.
        except (ValueError, TypeError, TOMLKitError) as error:
            raise PublisherError(str(error)) from error
        for relative, text in {**found.files, **settings}.items():
            print(f"Updating {relative}")
            write(root / relative, text)


def _git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
        )
    except subprocess.CalledProcessError as error:
        raise PublisherError(
            f"git {' '.join(args)} failed in {root}: {error.stderr.strip()}"
        ) from error
    else:
        return result.stdout.strip()


def template_commit(template: Path) -> str:
    """The template checkout's commit, which must be its remote's current `main`."""
    _git(template, "fetch", "--quiet", "origin", "main")
    if _git(template, "status", "--porcelain"):
        raise PublisherError(
            f"{template}: commit or discard local changes, so the pin names a "
            "published commit"
        )
    head = _git(template, "rev-parse", "HEAD")
    main = _git(template, "rev-parse", "FETCH_HEAD")
    if head != main:
        raise PublisherError(
            f"{template}: check out origin/main ({main}), so the publisher pins "
            "the current template"
        )
    return head


def _repository_name(root: Path) -> str:
    """The repository's name on GitHub, from its origin, else its folder's name."""
    try:
        url = _git(root, "remote", "get-url", "origin")
    except PublisherError:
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
        apply(root, _repository_name(root), commit, args.select)
    except (RepoStandardsError, MarketplaceError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0
