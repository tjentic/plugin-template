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
