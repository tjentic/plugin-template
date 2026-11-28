"""Check the published identities of skills in a TJentic plugin."""

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


def frontmatter(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = lines.index("---", 1)
    fields = yaml.safe_load("\n".join(lines[1:end]))
    if not isinstance(fields, dict) or not any(
        line.strip() for line in lines[end + 1 :]
    ):
        raise ValueError(f"{path}: expected skill metadata and instructions")
    return fields


def has_python(root: Path) -> bool:
    if (root / "pyproject.toml").is_file():
        return True
    files = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "ls-files",
            "-z",
            "--cached",
            "--others",
            "--exclude-standard",
            "--",
            "*.py",
            "*.pyi",
        ],
        capture_output=True,
        check=False,
    )
    if files.returncode == 0:
        return bool(files.stdout)
    # An unpacked plugin can also be checked before git init.
    return any(root.rglob("*.py")) or any(root.rglob("*.pyi"))


def check_python_plugin(root: Path) -> None:
    claude_path = root / ".claude/settings.json"
    codex_path = root / ".codex/config.toml"
    plugin = "python@tjentic-python"
    if not claude_path.is_file() or not codex_path.is_file():
        raise ValueError(
            f"Select {plugin} in .claude/settings.json and .codex/config.toml "
            "for contributors to this Python code."
        )
    claude = json.loads(claude_path.read_text(encoding="utf-8-sig"))
    codex = tomllib.loads(codex_path.read_text(encoding="utf-8"))
    if claude.get("enabledPlugins", {}).get(plugin) is not True:
        raise ValueError(f"{claude_path}: enable {plugin} under enabledPlugins")
    if codex.get("plugins", {}).get(plugin, {}).get("enabled") is not True:
        raise ValueError(f"{codex_path}: enable {plugin} under plugins")
    market = "tjentic-python"
    claude_source = (
        claude.get("extraKnownMarketplaces", {}).get(market, {}).get("source", {})
    )
    codex_source = codex.get("marketplaces", {}).get(market, {})
    if (claude_source.get("source"), claude_source.get("repo")) != (
        "github",
        "tjentic/python-standards",
    ):
        raise ValueError(f"{claude_path}: declare the {market} GitHub marketplace")
    if (codex_source.get("source_type"), codex_source.get("source")) != (
        "git",
        "https://github.com/tjentic/python-standards.git",
    ):
        raise ValueError(f"{codex_path}: declare the {market} Git marketplace")


def check(root: Path, repository: str) -> list[str]:
    namespace = repository.removesuffix("-standards")
    if repository == "plugin-template":
        namespace = "template"
    names = []
    for manifest in MANIFESTS:
        path = root / manifest
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError(f"{path}: expected a plugin manifest")
            if "name" in data:
                names.append(data["name"])
    if not names or any(name != namespace for name in names):
        raise ValueError(f"Expected plugin namespace {namespace!r}, found {names!r}")

    directory = root / "skills"
    skills = (
        sorted(folder / "SKILL.md" for folder in directory.iterdir() if folder.is_dir())
        if directory.is_dir()
        else []
    )
    if not skills:
        raise ValueError("Expected at least one skills/<task>/SKILL.md")
    identities = []
    for path in skills:
        fields = frontmatter(path)
        name = path.parent.name
        if fields.get("name") != name or not SLUG.fullmatch(name) or len(name) > 64:
            raise ValueError(f"{path}: use a valid skill name matching its directory")
        if f"-{namespace}-" in f"-{name}-":
            raise ValueError(f"{namespace}:{name} repeats the plugin namespace")
        if (
            not isinstance(fields.get("description"), str)
            or not str(fields["description"]).strip()
        ):
            raise ValueError(f"{path}: describe when to use the skill")
        identities.append(f"{namespace}:{name}")
    if has_python(root):
        check_python_plugin(root)
    return identities


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repository-name", help="GitHub repository name")
    args = parser.parse_args()
    try:
        names = check(args.root, args.repository_name or args.root.resolve().name)
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(error, file=sys.stderr)
        return 1
    print("\n".join(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
