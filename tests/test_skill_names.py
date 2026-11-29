import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/new-skill/scripts/check_skills.py"
)


@pytest.mark.parametrize(
    ("plugin", "skill", "declared", "valid"),
    [
        ("documentation", "repository-readme", "repository-readme", True),
        ("documentation-standards", "repository-readme", "repository-readme", False),
        (
            "documentation",
            "apply-documentation-standards",
            "apply-documentation-standards",
            False,
        ),
        ("documentation", "repository-readme", "apply", False),
        ("documentation", "", "", False),
    ],
)
def test_published_identity(
    tmp_path: Path, plugin: str, skill: str, declared: str, valid: bool
) -> None:
    (tmp_path / "plugin.json").write_text(
        json.dumps({"name": plugin}), encoding="utf-8"
    )
    if skill:
        folder = tmp_path / "skills" / skill
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {declared}\n"
            "description: Review the README.\n---\nRead the guide.\n",
            encoding="utf-8",
        )
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--repository-name",
            "documentation-standards",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert (result.returncode == 0) == valid
    if valid:
        assert result.stdout.strip() == f"{plugin}:{skill}"


@pytest.mark.parametrize(
    ("claude_enabled", "codex_enabled", "valid"),
    [
        (True, True, True),
        (False, True, False),
        (True, False, False),
        (None, None, False),
    ],
)
def test_python_hook_requires_project_plugins(
    tmp_path: Path, claude_enabled: bool | None, codex_enabled: bool | None, valid: bool
) -> None:
    (tmp_path / "plugin.json").write_text('{"name":"sample"}', encoding="utf-8")
    skill = tmp_path / "skills/run"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: run\ndescription: Run the sample.\n---\nRun it.\n", encoding="utf-8"
    )
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "startup.py").touch()
    plugin = "python@tjentic-python"
    if claude_enabled is not None:
        (tmp_path / ".claude").mkdir()
        (tmp_path / ".claude/settings.json").write_text(
            json.dumps(
                {
                    "enabledPlugins": {plugin: claude_enabled},
                    "extraKnownMarketplaces": {
                        "tjentic-python": {
                            "source": {
                                "source": "github",
                                "repo": "tjentic/python-standards",
                            }
                        }
                    },
                }
            ),
            encoding="utf-8",
        )
    if codex_enabled is not None:
        (tmp_path / ".codex").mkdir()
        (tmp_path / ".codex/config.toml").write_text(
            '[marketplaces.tjentic-python]\nsource_type = "git"\n'
            'source = "https://github.com/tjentic/python-standards.git"\n'
            f'[plugins."{plugin}"]\nenabled = {str(codex_enabled).lower()}\n',
            encoding="utf-8",
        )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--repository-name", "sample"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert (result.returncode == 0) == valid
    if not valid:
        assert plugin in result.stderr


@pytest.mark.parametrize(
    ("body", "convention", "valid"),
    [
        (
            "# Diagram\n\nDraw in Mermaid. See [layout](../page-layout/SKILL.md).",
            False,
            True,
        ),
        (
            "Read the [diagram rule](../../standards/convention/diagram.md).",
            False,
            False,
        ),
        ('Read [the rule](<../../docs/rule.md#use> "rule").', False, False),
        ("Use the [conventions](../../docs/).", False, False),
        ("Change the [templates](../../src/templates/).", False, True),
        (
            "Read [a reference](references/detail.md) and [docs](https://x.org/a.md).",
            False,
            True,
        ),
        ("````markdown\n[Example](../../docs/example.md)\n````\nDraw it.", False, True),
        ("# Diagram\n\nDraw in Mermaid.", True, False),
    ],
)
def test_rules_live_in_their_skill(
    tmp_path: Path, body: str, convention: bool, valid: bool
) -> None:
    (tmp_path / "plugin.json").write_text('{"name":"documentation"}', encoding="utf-8")
    for name in ("diagram", "page-layout"):
        folder = tmp_path / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Use for {name}.\n---\n\n{body}\n",
            encoding="utf-8",
        )
    (tmp_path / "skills/diagram/references").mkdir()
    (tmp_path / "skills/diagram/references/detail.md").touch()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/rule.md").touch()
    (tmp_path / "src/templates").mkdir(parents=True)
    (tmp_path / "src/templates/AGENTS.md.in").touch()
    (tmp_path / "standards/convention").mkdir(parents=True)
    if convention:
        (tmp_path / "standards/convention/diagram.md").write_text("# Diagram\n")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--repository-name",
            "documentation-standards",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert (result.returncode == 0) == valid, result.stderr
