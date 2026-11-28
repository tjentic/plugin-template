"""Select contributor plugins from a declarative catalog."""

import json
import tomllib
from collections.abc import Iterable, MutableMapping
from importlib.resources import files
from pathlib import Path, PurePosixPath
from typing import Any

import tomlkit
import yaml

CLAUDE = ".claude/settings.json"
CODEX = ".codex/config.toml"


def table(value: Any, name: str) -> MutableMapping[str, Any]:
    if not isinstance(value, MutableMapping):
        raise TypeError(f"{name} must be a table")
    return value


def matches_files(paths: list[PurePosixPath], patterns: list[str]) -> bool:
    for pattern in patterns:
        if any(path.match(pattern, case_sensitive=True) for path in paths):
            return True
    return False


def required_entries(
    paths: Iterable[str], catalog: Path | None, selected: Iterable[str]
) -> dict[str, dict[str, Any]]:
    source = catalog or files(__package__).joinpath("catalog.toml")
    policy = tomllib.loads(source.read_text(encoding="utf-8"))
    standards = table(policy.get("standards"), "standards")
    markets = table(policy.get("marketplaces"), "marketplaces")
    wanted = set(selected)
    if missing := wanted.difference(standards):
        raise ValueError(f"Unknown standards: {', '.join(sorted(missing))}")
    names = [PurePosixPath(path) for path in paths]
    claude: dict[str, Any] = {"extraKnownMarketplaces": {}, "enabledPlugins": {}}
    codex: dict[str, Any] = {"marketplaces": {}, "plugins": {}}
    for key, raw in standards.items():
        entry = table(raw, key)
        plugin = entry.get("plugin")
        if not isinstance(plugin, str) or plugin.count("@") != 1:
            raise ValueError(f"{key}: expected plugin@marketplace")
        name, market = plugin.split("@")
        if not name or not market or market not in markets:
            raise ValueError(
                f"{key}: unknown marketplace or empty plugin name: {plugin}"
            )
        patterns = entry.get("match", [])
        if not isinstance(patterns, list) or not all(
            isinstance(pattern, str) and pattern for pattern in patterns
        ):
            raise ValueError(f"{key}.match must be a list of glob patterns")
        if key not in wanted and not matches_files(names, patterns):
            continue
        provider = table(markets[market], market)
        for host in ("claude", "codex"):
            if not table(provider.get(host), f"{market}.{host}"):
                raise ValueError(f"{market}.{host} needs a marketplace source")
        claude["enabledPlugins"][plugin] = True
        codex["plugins"][plugin] = {"enabled": True}
        claude["extraKnownMarketplaces"][market] = {"source": provider["claude"]}
        codex["marketplaces"][market] = provider["codex"]
    return {CLAUDE: claude, CODEX: codex} if codex["plugins"] else {}


def merge(
    settings: MutableMapping[str, Any],
    required: dict[str, Any],
    prefix: tuple[str, ...] = (),
) -> list[str]:
    changes = []
    for key, expected in required.items():
        path = (*prefix, key)
        if key not in settings:
            settings[key] = expected
            changes.append(".".join(path))
        elif isinstance(expected, dict):
            changes.extend(merge(table(settings[key], ".".join(path)), expected, path))
        elif expected is True and path[0] in {"enabledPlugins", "plugins"}:
            if settings[key] is not True:
                settings[key] = True
                changes.append(".".join(path))
        elif settings[key] != expected:
            raise ValueError(f"Conflicting marketplace setting at {'.'.join(path)}")
    return changes


def settings_updates(
    paths: Iterable[str],
    existing: dict[str, str],
    *,
    catalog: Path | None = None,
    selected: Iterable[str] = (),
) -> dict[str, str]:
    """Render only the files that need changes; generators can pass planned paths."""
    return render_updates(required_entries(paths, catalog, selected), existing)


def render_updates(
    entries: dict[str, dict[str, Any]], existing: dict[str, str]
) -> dict[str, str]:
    updates = {}
    for path, required in entries.items():
        current = existing.get(path)
        if path == CLAUDE:
            data = json.loads(current) if current is not None else {}
            if merge(table(data, path), required):
                updates[path] = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        else:
            document = tomlkit.parse(current or "")
            if merge(document, required):
                updates[path] = tomlkit.dumps(document)
    return updates


WORKFLOW = ".github/workflows/repository-standards.yml"


def workflow_text(catalog_path: str | None = None, selected: Iterable[str] = ()) -> str:
    """Build a reusable-workflow caller with the same policy as local setup."""
    source = files(__package__).joinpath("workflow.yml").read_text(encoding="utf-8")
    choices = list(selected)
    inputs = {}
    if catalog_path:
        inputs["catalog"] = catalog_path
    if choices:
        inputs["select"] = "\n".join(choices)
    if not inputs:
        return source
    if any("${{" in value for value in inputs.values()):
        raise ValueError(
            "Workflow input values must be literal paths and catalog entries"
        )
    workflow = yaml.safe_load(source)
    workflow["jobs"]["standards"]["with"] = inputs
    return yaml.safe_dump(workflow, sort_keys=False)


def starter_files(
    paths: Iterable[str], *, catalog: Path | None = None, selected: Iterable[str] = ()
) -> dict[str, str]:
    """Use the same policy for the new repository and its future CI runs."""
    choices = tuple(selected)
    rendered = settings_updates(paths, {}, catalog=catalog, selected=choices)
    reference = None
    if catalog is not None:
        reference = ".github/standards-catalog.toml"
        rendered[reference] = catalog.read_text(encoding="utf-8")
    rendered[WORKFLOW] = workflow_text(reference, choices)
    return rendered
