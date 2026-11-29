import json
import subprocess
import tomllib
from pathlib import Path

import pytest

from repo_standards.selection import CLAUDE, CODEX


def command(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["repo-standards", args[0], str(root), *args[1:]],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )


def test_custom_catalog_and_manual_selection(tmp_path: Path) -> None:
    root = tmp_path / "example"
    root.mkdir()
    (root / ".gitignore").write_text("build/\n", encoding="utf-8")
    (root / "build").mkdir()
    (root / "build/ignored.orbit").touch()
    policy = tmp_path / "team.toml"
    policy.write_text(
        '[marketplaces.team]\nclaude = {source="git", url="https://example.org/plugins.git"}\n'
        'codex = {source_type="git", source="https://example.org/plugins.git"}\n'
        '[standards.space]\nplugin="cosmos@team"\nmatch=["*.orbit"]\n'
        '[standards.coach]\nplugin="training@team"\n',
        encoding="utf-8",
    )
    for git in (False, True):
        if git:
            subprocess.run(["git", "init", "-q", str(root)], check=True)
        assert command(root, "check", "--catalog", str(policy)).returncode == 0
        assert not (root / CLAUDE).exists()
    (root / "sub").mkdir()
    (root / "sub/pluto.orbit").touch()
    (root / "example.py").touch()
    missing = command(root, "check", "--catalog", str(policy))
    assert missing.returncode == 1 and "repo-standards apply" in missing.stderr
    assert not (root / CODEX).exists()
    args = ["--catalog", str(policy), "--select", "coach"]
    assert command(root, "apply", *args).returncode == 0
    expected = {"cosmos@team", "training@team"}
    assert set(json.loads((root / CLAUDE).read_text())["enabledPlugins"]) == expected
    assert set(tomllib.loads((root / CODEX).read_text())["plugins"]) == expected
    assert command(root, "check", *args).returncode == 0


def test_second_stack_preserves_project_settings(tmp_path: Path) -> None:
    codex = tmp_path / CODEX
    codex.parent.mkdir()
    codex.write_text(
        '# keep this comment\n[plugins."other@team"]\nenabled = false\n',
        encoding="utf-8",
    )
    first = command(tmp_path, "apply", "--select", "rust")
    assert first.returncode == 0, first.stderr
    (tmp_path / "Cargo.toml").touch()
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks/update.py").touch()
    assert command(tmp_path, "check").returncode == 1
    assert command(tmp_path, "apply").returncode == 0
    before = [p.read_bytes() for p in (codex, tmp_path / CLAUDE)]
    assert "keep this comment" in codex.read_text()
    assert tomllib.loads(codex.read_text())["plugins"] == {
        "other@team": {"enabled": False},
        "python@tjentic-python": {"enabled": True},
        "rust@tjentic-rust": {"enabled": True},
    }
    assert command(tmp_path, "apply").returncode == 0
    assert before == [p.read_bytes() for p in (codex, tmp_path / CLAUDE)]


@pytest.mark.parametrize(
    "existing", ["[broken", '[marketplaces.tjentic-rust]\nsource_type="local"\n']
)
def test_both_configs_validated_before_write(tmp_path: Path, existing: str) -> None:
    codex = tmp_path / CODEX
    codex.parent.mkdir()
    codex.write_text(existing, encoding="utf-8")
    (tmp_path / "Cargo.toml").touch()
    failed = command(tmp_path, "apply")
    assert failed.returncode != 0
    assert codex.read_text() == existing
    assert not (tmp_path / CLAUDE).exists()


def test_workflow_carries_custom_policy_into_ci(tmp_path: Path) -> None:
    import yaml

    from repo_standards import starter_files
    from repo_standards.selection import WORKFLOW

    catalog = tmp_path / "team.toml"
    catalog.write_text(
        '[marketplaces.team]\nclaude={source="github",repo="other/catalog"}\n'
        'codex={source_type="git",source="https://example.org/plugins.git"}\n'
        '[standards.docs]\nplugin="manuals@team"\n',
        encoding="utf-8",
    )
    scaffold = starter_files(["source.file"], catalog=catalog, selected=["docs"])
    assert scaffold[".github/standards-catalog.toml"] == catalog.read_text()
    caller = yaml.safe_load(scaffold[WORKFLOW])["jobs"]["standards"]["with"]
    assert caller == {"catalog": ".github/standards-catalog.toml", "select": "docs"}
    args = ["--catalog", str(catalog), "--select", "docs", "--workflow"]
    assert command(tmp_path, "apply", *args).returncode == 0
    job = yaml.safe_load((tmp_path / WORKFLOW).read_text())["jobs"]["standards"]
    assert job["with"] == {"catalog": "team.toml", "select": "docs"}
    assert command(tmp_path, "check", *args).returncode == 0
    (tmp_path / WORKFLOW).write_text("custom workflow\n", encoding="utf-8")
    assert command(tmp_path, "apply", *args).returncode != 0
    assert (tmp_path / WORKFLOW).read_text() == "custom workflow\n"


def test_bundled_frameworks_need_explicit_selection(tmp_path: Path) -> None:
    (tmp_path / "Cargo.toml").write_text(
        '[dependencies]\ndiesel = "2"\nsea-orm = "1"\nsqlx = "0.8"\n', encoding="utf-8"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.rs").write_text("use sea_orm::Database;\n", encoding="utf-8")
    assert command(tmp_path, "apply").returncode == 0
    detected = json.loads((tmp_path / CLAUDE).read_text())["enabledPlugins"]
    assert set(detected) == {"rust@tjentic-rust"}
    args = ["--select", "diesel", "--select", "seaorm", "--select", "sqlx"]
    assert command(tmp_path, "check", *args).returncode == 1
    assert command(tmp_path, "apply", *args).returncode == 0
    codex = tomllib.loads((tmp_path / CODEX).read_text())
    assert set(codex["plugins"]) == {
        "rust@tjentic-rust",
        "diesel@tjentic-rust",
        "seaorm@tjentic-rust",
        "sqlx@tjentic-rust",
    }
    assert set(codex["marketplaces"]) == {"tjentic-rust"}
    assert command(tmp_path, "check", *args).returncode == 0


@pytest.mark.parametrize("entry", ["learning", "documentation"])
def test_entry_needs_explicit_selection(tmp_path: Path, entry: str) -> None:
    (tmp_path / "pyproject.toml").write_text(
        "[project]\nname = 'x'\n", encoding="utf-8"
    )
    (tmp_path / "README.md").write_text("# x\n", encoding="utf-8")
    assert command(tmp_path, "apply").returncode == 0
    detected = json.loads((tmp_path / CLAUDE).read_text())["enabledPlugins"]
    assert set(detected) == {"python@tjentic-python"}
    args = ["--select", entry]
    plugin = f"{entry}@tjentic-{entry}"
    assert command(tmp_path, "check", *args).returncode == 1
    assert command(tmp_path, "apply", *args).returncode == 0
    claude = json.loads((tmp_path / CLAUDE).read_text())
    assert claude["enabledPlugins"][plugin] is True
    assert claude["extraKnownMarketplaces"][f"tjentic-{entry}"]["source"] == {
        "source": "github",
        "repo": f"tjentic/{entry}-standards",
    }
    codex = tomllib.loads((tmp_path / CODEX).read_text())
    assert codex["plugins"][plugin]["enabled"] is True
    assert command(tmp_path, "check", *args).returncode == 0
