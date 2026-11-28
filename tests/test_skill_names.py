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
