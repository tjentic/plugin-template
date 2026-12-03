import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from marketplace.catalog import Catalog

from repo_standards.plugin_layout import CORE_CONVENTIONS, Skill
from repo_standards.skill_names import PluginCheckError, check, name_warnings

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/template/skills/tasks/new-skill/scripts/check_skills.py"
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
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    plugin: str,
    skill: str,
    declared: str,
    valid: bool,
    skill_text: Callable[..., str],
    select_template: Callable[..., None],
) -> None:
    make_plugin(tmp_path, plugin, [f"conventions/{skill}"] if skill else [])
    select_template(tmp_path)
    if skill:
        (
            tmp_path / "plugins" / plugin / "skills/conventions" / skill / "SKILL.md"
        ).write_text(skill_text(declared), encoding="utf-8")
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
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    claude_enabled: bool | None,
    codex_enabled: bool | None,
    valid: bool,
) -> None:
    make_plugin(tmp_path, "sample", ["tasks/run"])
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "startup.py").touch()
    plugin = "python@tjentic"
    template = {"template@tjentic": True}
    if claude_enabled is not None:
        (tmp_path / ".claude").mkdir()
        (tmp_path / ".claude/settings.json").write_text(
            json.dumps(
                {
                    "enabledPlugins": {plugin: claude_enabled, **template},
                    "extraKnownMarketplaces": {
                        "tjentic": {
                            "source": {
                                "source": "github",
                                "repo": "tjentic/marketplace",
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
            '[marketplaces.tjentic]\nsource_type = "git"\n'
            'source = "https://github.com/tjentic/marketplace.git"\n'
            f'[plugins."{plugin}"]\nenabled = {str(codex_enabled).lower()}\n'
            '[plugins."template@tjentic"]\nenabled = true\n',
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
            "Read the [diagram rule](../../../../../standards/convention/diagram.md).",
            False,
            False,
        ),
        ('Read [the rule](<../../../../../docs/rule.md#use> "rule").', False, False),
        ("Use the [conventions](../../../../../docs/).", False, False),
        ("Change the [templates](../../../../../src/templates/).", False, True),
        (
            "Read [a reference](references/detail.md) and [docs](https://x.org/a.md).",
            False,
            True,
        ),
        (
            "````markdown\n[Example](../../../../../docs/example.md)\n````\nDraw it.",
            False,
            True,
        ),
        ("# Diagram\n\nDraw in Mermaid.", True, False),
    ],
)
def test_rules_live_in_their_skill(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    body: str,
    convention: bool,
    valid: bool,
    skill_text: Callable[..., str],
    select_template: Callable[..., None],
) -> None:
    plugin = make_plugin(
        tmp_path, "documentation", ["conventions/diagram", "conventions/page-layout"]
    )
    for name in ("diagram", "page-layout"):
        folder = plugin / "skills/conventions" / name
        (folder / "SKILL.md").write_text(skill_text(name, body), encoding="utf-8")
    (plugin / "skills/conventions/diagram/references").mkdir()
    (plugin / "skills/conventions/diagram/references/detail.md").touch()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/rule.md").touch()
    (tmp_path / "src/templates").mkdir(parents=True)
    (tmp_path / "src/templates/AGENTS.md.in").touch()
    (tmp_path / "standards/convention").mkdir(parents=True)
    if convention:
        (tmp_path / "standards/convention/diagram.md").write_text("# Diagram\n")
    select_template(tmp_path)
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


PLACE = "move it to skills/conventions/<name>/SKILL.md or skills/tasks/<name>/SKILL.md"


def failures(root: Path, catalog: Catalog, repository: str = "sample") -> list[str]:
    with pytest.raises(PluginCheckError) as raised:
        check(root, repository, catalog)
    return str(raised.value).splitlines()


def test_check_lists_every_skill_of_every_plugin(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "rust", ["conventions/testing", "tasks/review"])
    make_plugin(
        tmp_path, "diesel", ["conventions/persistence"], ["./skills/conventions/"]
    )
    report = check(tmp_path, "rust-standards", catalog)
    assert report.identities == ["diesel:persistence", "rust:testing", "rust:review"]


@pytest.mark.parametrize(
    "skill",
    ["flat", "conventions/family/member", "other/thing", "tasks/deep/er/nesting"],
)
def test_check_rejects_a_skill_outside_the_two_folders(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog, skill: str
) -> None:
    plugin = make_plugin(tmp_path, "sample", ["conventions/testing", skill])
    assert failures(tmp_path, catalog) == [f"{plugin}/skills/{skill}/SKILL.md: {PLACE}"]


def test_check_reaches_framework_plugins(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "rust", ["conventions/testing"])
    diesel = make_plugin(
        tmp_path,
        "diesel",
        ["conventions/persistence", "flat"],
        ["./skills/conventions/"],
    )
    assert failures(tmp_path, catalog, "rust-standards") == [
        f"{diesel}/skills/flat/SKILL.md: {PLACE}"
    ]


def test_check_requires_the_main_plugin_under_plugins(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "diesel", ["conventions/persistence"])
    [line] = failures(tmp_path, catalog, "rust-standards")
    assert line.startswith(f"{tmp_path}/plugins/rust: rust-standards publishes")


def test_check_rejects_a_plugin_or_skills_at_the_repository_root(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    root_manifest = tmp_path / ".claude-plugin/plugin.json"
    root_manifest.parent.mkdir()
    root_manifest.write_text('{"name": "sample"}', encoding="utf-8")
    (tmp_path / ".claude-plugin/marketplace.json").write_text("{}", encoding="utf-8")
    root_skill = tmp_path / "skills/testing/SKILL.md"
    root_skill.parent.mkdir(parents=True)
    root_skill.write_text(
        "---\nname: testing\ndescription: Use for tests.\n---\nTest it.\n",
        encoding="utf-8",
    )
    assert failures(tmp_path, catalog) == [
        f"{root_manifest}: move the plugin to plugins/<plugin>/",
        f"{root_skill}: move it to plugins/<plugin>/skills/<kind>/<name>/SKILL.md",
    ]


def test_check_names_a_plugin_by_its_folder(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "rust", ["conventions/testing"])
    diesel = make_plugin(tmp_path, "diesel", ["conventions/persistence"])
    for manifest in (".claude-plugin", ".codex-plugin"):
        (diesel / manifest / "plugin.json").write_text(
            json.dumps({"name": "orm", "skills": ["./skills/conventions/"]}),
            encoding="utf-8",
        )
    assert failures(tmp_path, catalog, "rust-standards") == [
        f"{diesel}/{manifest}/plugin.json: expected plugin namespace 'diesel', "
        "found 'orm'"
        for manifest in (".claude-plugin", ".codex-plugin")
    ]


@pytest.mark.parametrize("manifest", [".claude-plugin", ".codex-plugin"])
@pytest.mark.parametrize("missing", ["conventions", "tasks"])
def test_check_requires_each_manifest_to_list_each_folder(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    catalog: Catalog,
    manifest: str,
    missing: str,
) -> None:
    plugin = make_plugin(tmp_path, "sample", ["conventions/testing", "tasks/review"])
    path = plugin / manifest / "plugin.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["skills"].remove(f"./skills/{missing}/")
    path.write_text(json.dumps(data), encoding="utf-8")
    assert failures(tmp_path, catalog) == [
        f"{path}: list ./skills/{missing}/ in `skills`"
    ]


@pytest.mark.parametrize(
    "listed",
    [
        ["./skills/conventions/", "./skills/tasks/"],
        ["skills/conventions", "skills/tasks"],
        ["./skills/tasks/", "./skills/conventions/", "./skills/extra/"],
    ],
)
def test_check_accepts_equivalent_manifest_paths(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    catalog: Catalog,
    listed: list[str],
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing", "tasks/review"], listed)
    assert check(tmp_path, "sample", catalog).identities == [
        "sample:testing",
        "sample:review",
    ]


def test_check_lists_only_the_folders_a_plugin_has(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"], ["./skills/conventions/"])
    assert check(tmp_path, "sample", catalog).identities == ["sample:testing"]


def test_check_accepts_one_path_string_and_rejects_a_missing_manifest(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    plugin = make_plugin(tmp_path, "sample", ["conventions/testing"])
    (plugin / ".claude-plugin/plugin.json").write_text(
        json.dumps({"name": "sample", "skills": "./skills/conventions/"}),
        encoding="utf-8",
    )
    (plugin / ".codex-plugin/plugin.json").unlink()
    assert failures(tmp_path, catalog) == [
        f"{plugin}/.codex-plugin/plugin.json: missing plugin manifest"
    ]


def test_check_allows_only_name_and_description_in_frontmatter(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    catalog: Catalog,
    skill_text: Callable[..., str],
) -> None:
    plugin = make_plugin(tmp_path, "sample", ["conventions/testing"])
    path = plugin / "skills/conventions/testing/SKILL.md"
    path.write_text(
        skill_text("testing", extra="kind: convention\nmetadata:\n  owner: me\n"),
        encoding="utf-8",
    )
    assert failures(tmp_path, catalog) == [
        f"{path}: frontmatter holds only name and description, not kind, metadata"
    ]


def test_check_rejects_one_name_in_both_folders(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/review", "tasks/review"])
    [line] = failures(tmp_path, catalog)
    assert line.startswith("sample:review is defined in 2 places")


def test_check_requires_a_skill_in_each_plugin(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    empty = make_plugin(tmp_path, "empty", [])
    assert failures(tmp_path, catalog) == [
        (
            f"{empty}: expected at least one skills/conventions/<name>/SKILL.md "
            "or skills/tasks/<name>/SKILL.md"
        )
    ]


def test_check_reports_every_problem_at_once(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["flat", "conventions/testing"], [])
    assert len(failures(tmp_path, catalog)) == 3


def test_language_repository_warns_about_each_missing_core_convention(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    present = ["code-style", "testing"]
    make_plugin(
        tmp_path,
        "python",
        [f"conventions/{name}" for name in present] + ["tasks/review"],
    )
    report = check(tmp_path, "python-standards", catalog)
    assert report.warnings == [
        "python lacks the core conventions: "
        + ", ".join(name for name in CORE_CONVENTIONS if name not in present)
    ]
    assert "naming" in report.warnings[0]


def test_language_repository_with_every_core_convention_is_quiet(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "python", [f"conventions/{n}" for n in CORE_CONVENTIONS])
    assert check(tmp_path, "python-standards", catalog).warnings == []


@pytest.mark.parametrize(
    "repository", ["documentation-standards", "unlisted-standards"]
)
def test_other_repositories_are_not_asked_for_core_conventions(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    catalog: Catalog,
    repository: str,
) -> None:
    make_plugin(
        tmp_path, repository.removesuffix("-standards"), ["conventions/testing"]
    )
    assert check(tmp_path, repository, catalog).warnings == []


def test_a_framework_plugin_is_not_asked_for_core_conventions(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "rust", [f"conventions/{n}" for n in CORE_CONVENTIONS])
    make_plugin(
        tmp_path, "diesel", ["conventions/persistence"], ["./skills/conventions/"]
    )
    assert check(tmp_path, "rust-standards", catalog).warnings == []


def test_command_prints_warnings_and_still_passes(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    select_template: Callable[..., None],
) -> None:
    make_plugin(tmp_path, "python", ["conventions/code-style"])
    select_template(tmp_path, "python")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--repository-name",
            "python-standards",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert "warning: python lacks the core conventions: naming," in result.stderr


@pytest.mark.parametrize(
    ("skills", "warned"),
    [
        (["migrations", "naming"], []),
        (["code-style", "code-excerpts"], []),
        (["errors-carriers", "errors-results"], []),
        (["error-handling", "project-layout"], []),
        (["one-cutover", "naming"], ["one-cutover"]),
    ],
)
def test_name_warnings_ask_for_one_word_unless_a_sibling_needs_telling_apart(
    skills: list[str], warned: list[str]
) -> None:
    found = name_warnings(
        "sample", [Skill(Path(name), "conventions", name) for name in skills]
    )
    assert [warning.partition(":")[2].partition(":")[0] for warning in found] == warned


def test_check_rejects_a_stale_skill_name_outside_designs(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    (tmp_path / "designs").mkdir()
    (tmp_path / "designs/rename.md").write_text(
        "`sample:tests` became `sample:testing`.\n", encoding="utf-8"
    )
    (tmp_path / "AGENTS.md").write_text("Run `sample:tests`.\n", encoding="utf-8")
    assert failures(tmp_path, catalog) == [
        (
            f"{tmp_path / 'AGENTS.md'}: sample:tests is not a published skill; "
            "name its replacement"
        )
    ]


@pytest.mark.parametrize("selected", [True, False])
def test_command_requires_the_publisher_to_select_the_template(
    tmp_path: Path,
    make_plugin: Callable[..., Path],
    selected: bool,
    select_template: Callable[..., None],
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    if selected:
        select_template(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--repository-name",
            "sample",
            "--select",
            "template",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert (result.returncode == 0) == selected, result.stderr
    if not selected:
        assert result.stderr.count("--select template") == 1


def test_check_requires_a_readme_row_for_each_skill_of_a_tabled_plugin(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing", "tasks/review"])
    readme = tmp_path / "README.md"
    readme.write_text(
        "| Skill | Covers |\n| --- | --- |\n| `sample:testing` | Tests |\n",
        encoding="utf-8",
    )
    assert failures(tmp_path, catalog) == [
        f"{readme}: add a table row for sample:review"
    ]


def test_check_warns_about_a_hyphenated_name_without_a_sibling(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing", "tasks/one-cutover"])
    assert check(tmp_path, "sample", catalog).warnings == [
        (
            "sample:one-cutover: use one plain word, or hyphenate only beside a "
            "sibling that one word can't tell apart"
        )
    ]


def test_check_reports_a_file_that_is_not_utf8_once(
    tmp_path: Path, make_plugin: Callable[..., Path], catalog: Catalog
) -> None:
    make_plugin(tmp_path, "sample", ["conventions/testing"])
    readme = tmp_path / "README.md"
    readme.write_bytes(b"caf\xe9\n")
    assert failures(tmp_path, catalog) == [f"{readme}: save it as UTF-8"]
