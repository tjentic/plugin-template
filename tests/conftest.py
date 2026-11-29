import subprocess
from pathlib import Path

import pytest
from marketplace.catalog import Catalog

MARKETPLACE_URL = "https://github.com/tjentic/marketplace.git"

PLUGINS = """\
name = "tjentic"
display-name = "TJentic"
owner = "TJentic"
description = "A small stand-in for the tjentic marketplace's list."

[plugins.documentation]
repository = "documentation-standards"

[plugins.learning]
repository = "learning-standards"

[plugins.python]
repository = "python-standards"
match = ["pyproject.toml", "*.py", "*.pyi"]

[plugins.rust]
repository = "rust-standards"
match = ["Cargo.toml", "*.rs"]

[plugins.diesel]
repository = "rust-standards"
path = "plugins/diesel"
dependencies = ["rust"]

[plugins.template]
repository = "plugin-template"
"""


def git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "-C",
            str(root),
            *args,
        ],
        check=True,
        capture_output=True,
    )


@pytest.fixture(autouse=True)
def published_marketplace(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Serve a local repository wherever the code clones the marketplace.

    Git rewrites the marketplace's GitHub URL to this folder for every process the
    test starts, so no test reaches the network.
    """
    remote = tmp_path_factory.mktemp("marketplace")
    git(remote, "init", "-q")
    (remote / "plugins.toml").write_text(PLUGINS, encoding="utf-8")
    git(remote, "add", "plugins.toml")
    git(remote, "commit", "-q", "-m", "List the plugins")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.{remote.as_uri()}.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", MARKETPLACE_URL)
    return remote


@pytest.fixture
def catalog(published_marketplace: Path) -> Catalog:
    return Catalog.read(published_marketplace / "plugins.toml")
