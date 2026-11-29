"""Check the published identities of skills in a TJentic plugin."""

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import yaml
from marketplace.errors import MarketplaceError
from tomlkit.exceptions import TOMLKitError

from repo_standards.cli import update
from repo_standards.errors import RepoStandardsError

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json")
FENCE = re.compile(r"^(`{3,}|~{3,}).*?^\1[ \t]*$", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")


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


def pointers(root: Path, skill: Path) -> list[str]:
    """List links from a skill to Markdown in its plugin that lives outside skills/.

    A host loads only the skill's body and reads a linked file only if the model
    chooses to, so a rule kept elsewhere in the plugin can be skipped.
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
            and not resolved.is_relative_to((root / "skills").resolve())
            and (resolved.suffix == ".md" or any(resolved.glob("*.md")))
        ):
            found.append(target)
    return found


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
    conventions = root / "standards" / "convention"
    if conventions.is_dir() and any(conventions.iterdir()):
        raise ValueError(
            f"{conventions}: move each convention into the SKILL.md that applies it"
        )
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
        if linked := pointers(root, path):
            raise ValueError(
                f"{path}: put the rule in this skill instead of linking to "
                + ", ".join(linked)
            )
        identities.append(f"{namespace}:{name}")
    return identities


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repository-name", help="GitHub repository name")
    parser.add_argument("--select", action="append", default=[])
    args = parser.parse_args()
    try:
        names = check(args.root, args.repository_name or args.root.resolve().name)
        if not update(args.root.resolve(), None, args.select, False):
            fix = ["repo-standards", "apply", str(args.root)]
            for entry in args.select:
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
    print("\n".join(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
