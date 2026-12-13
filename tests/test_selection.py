import json
import tomllib
from pathlib import Path

import pytest
import tomlkit
from marketplace.catalog import Catalog

from repo_standards.selection import (
    CLAUDE,
    CODEX,
    SelectionError,
    render_updates,
    required_entries,
    retire,
    starter_files,
    with_dependencies,
)


def test_required_entries_select_a_detected_plugin(catalog: Catalog) -> None:
    required = required_entries(["Cargo.toml", "src/lib.rs"], catalog, [])
    assert required[CLAUDE] == {
        "extraKnownMarketplaces": {
            "tjentic": {
                "source": {"source": "github", "repo": "tommystandards/marketplace"}
            }
        },
        "enabledPlugins": {"rust@tjentic": True},
    }
    assert required[CODEX] == {
        "marketplaces": {
            "tjentic": {
                "source_type": "git",
                "source": "https://github.com/tommystandards/marketplace.git",
            }
        },
        "plugins": {"rust@tjentic": {"enabled": True}},
    }


def test_required_entries_enable_dependencies_for_both_hosts(catalog: Catalog) -> None:
    required = required_entries([], catalog, ["diesel"])
    assert set(required[CLAUDE]["enabledPlugins"]) == {"diesel@tjentic", "rust@tjentic"}
    assert set(required[CODEX]["plugins"]) == {"diesel@tjentic", "rust@tjentic"}


def test_required_entries_select_nothing_without_a_match(catalog: Catalog) -> None:
    assert required_entries(["README.md"], catalog, []) == {}


def test_required_entries_reject_an_unknown_plugin(catalog: Catalog) -> None:
    with pytest.raises(
        SelectionError, match="Unknown plugins: ruts. Choose from: .*rust"
    ):
        required_entries([], catalog, ["ruts"])


def test_with_dependencies_follows_dependencies_of_dependencies(tmp_path: Path) -> None:
    listing = tmp_path / "plugins.toml"
    listing.write_text(
        'name = "t"\ndisplay-name = "T"\nowner = "T"\ndescription = "d"\n'
        '[plugins.top]\nrepository = "r"\ndependencies = ["middle"]\n'
        '[plugins.middle]\nrepository = "r"\ndependencies = ["base"]\n'
        '[plugins.base]\nrepository = "r"\n'
        '[plugins.other]\nrepository = "r"\n',
        encoding="utf-8",
    )
    assert with_dependencies(Catalog.read(listing), ["top"]) == [
        "base",
        "middle",
        "top",
    ]


def test_retire_removes_only_the_per_publisher_marketplaces() -> None:
    settings = {
        "extraKnownMarketplaces": {"tjentic-python": {}, "team": {}, "tjentic": {}},
        "enabledPlugins": {
            "python@tjentic-python": True,
            "rust@tjentic-rust": False,
            "tool@team": True,
            "python@tjentic": True,
        },
        "model": "opus",
    }
    assert retire(settings, "extraKnownMarketplaces", "enabledPlugins") == [
        "extraKnownMarketplaces.tjentic-python",
        "enabledPlugins.python@tjentic-python",
        "enabledPlugins.rust@tjentic-rust",
    ]
    assert settings == {
        "extraKnownMarketplaces": {"team": {}, "tjentic": {}},
        "enabledPlugins": {"tool@team": True, "python@tjentic": True},
        "model": "opus",
    }


def test_render_updates_replace_a_retired_entry_and_keep_other_settings(
    catalog: Catalog,
) -> None:
    existing = {
        CLAUDE: json.dumps(
            {
                "extraKnownMarketplaces": {
                    "tjentic-python": {
                        "source": {
                            "source": "github",
                            "repo": "tommystandards/python-standards",
                        }
                    },
                    "team": {"source": {"source": "github", "repo": "team/plugins"}},
                },
                "enabledPlugins": {"python@tjentic-python": True, "x@team": False},
            }
        ),
        CODEX: (
            "# keep this comment\n"
            '[marketplaces.tjentic-python]\nsource_type = "git"\n'
            'source = "https://github.com/tommystandards/python-standards.git"\n'
            '[marketplaces.team]\nsource_type = "git"\nsource = "https://example.org/t.git"\n'
            '[plugins."python@tjentic-python"]\nenabled = true\n'
            '[plugins."x@team"]\nenabled = false\n'
        ),
    }
    updates = render_updates(required_entries(["a.py"], catalog, []), existing)
    claude = json.loads(updates[CLAUDE])
    assert set(claude["extraKnownMarketplaces"]) == {"team", "tjentic"}
    assert claude["enabledPlugins"] == {"x@team": False, "python@tjentic": True}
    codex = tomlkit.parse(updates[CODEX])
    assert set(codex["marketplaces"]) == {"team", "tjentic"}
    assert codex["plugins"] == {
        "x@team": {"enabled": False},
        "python@tjentic": {"enabled": True},
    }
    assert "# keep this comment" in updates[CODEX]
    assert render_updates(required_entries(["a.py"], catalog, []), updates) == {}


def test_render_updates_report_a_conflicting_tjentic_marketplace(
    catalog: Catalog,
) -> None:
    existing = {
        CLAUDE: json.dumps(
            {
                "extraKnownMarketplaces": {
                    "tjentic": {"source": {"source": "directory", "path": "/x"}}
                }
            }
        )
    }
    with pytest.raises(
        SelectionError,
        match='Conflicting marketplace setting at .*: expected "github"',
    ):
        render_updates(required_entries(["a.py"], catalog, []), existing)


def test_render_updates_move_the_marketplace_from_its_old_organization(
    catalog: Catalog,
) -> None:
    existing = {
        CLAUDE: json.dumps(
            {
                "extraKnownMarketplaces": {
                    "tjentic": {
                        "source": {"source": "github", "repo": "tjentic/marketplace"}
                    }
                },
                "enabledPlugins": {"python@tjentic": True},
            }
        ),
        CODEX: '[marketplaces.tjentic]\nsource_type = "git"\n'
        'source = "https://github.com/tjentic/marketplace.git"\n\n'
        '[plugins."python@tjentic"]\nenabled = true\n',
    }
    updates = render_updates(required_entries(["a.py"], catalog, []), existing)
    claude = json.loads(updates[CLAUDE])
    assert claude["extraKnownMarketplaces"]["tjentic"]["source"]["repo"] == (
        "tommystandards/marketplace"
    )
    codex = tomllib.loads(updates[CODEX])
    assert codex["marketplaces"]["tjentic"]["source"] == (
        "https://github.com/tommystandards/marketplace.git"
    )
    assert render_updates(required_entries(["a.py"], catalog, []), updates) == {}


def test_starter_files_carry_the_selection_into_the_workflow(catalog: Catalog) -> None:
    files = starter_files(["Cargo.toml"], catalog=catalog, selected=["learning"])
    assert set(files) == {CLAUDE, CODEX, ".github/workflows/repository-standards.yml"}
    assert "learning@tjentic" in files[CLAUDE]
    assert "select: learning" in files[".github/workflows/repository-standards.yml"]
