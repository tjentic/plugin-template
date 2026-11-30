# Plugin template

Create a skill for a TJentic plugin with `template:new-skill`. In Claude Code,
invoke `/template:new-skill`. In Codex, select `template:new-skill` from the
skill picker. Give it the target repository and the task the skill should cover.
[Create a skill](skills/new-skill/SKILL.md)

A repository named `documentation-standards` publishes the plugin
`documentation`. Its README skill is `documentation:repository-readme`.
The plugin manifest owns the namespace. The skill directory and the `name` in
its `SKILL.md` both use the task name.

Decide whether something is a standard at all, and which publisher owns it, with
`template:placement`. [Placement rule](skills/placement/SKILL.md)

A new standard goes into the existing publisher repository that owns its
language or subject. A framework's conventions, such as SeaORM, SQLx or Tauri,
are a plugin inside its language's standards repository, listed in that
repository's marketplace with a relative source. Never create a repository for
it.

The plugin also has skills to add a hook (`template:new-hook`), check a plugin
(`template:check-plugin`) and move a plugin to newer template and tooling
revisions (`template:update-plugin`).
[Add a hook](skills/new-hook/SKILL.md) · [Check a plugin](skills/check-plugin/SKILL.md) · [Update a plugin](skills/update-plugin/SKILL.md)

## Set up a repository

Invoke `template:new-repo` to select contributor standards for a new or existing
repository. The CLI reads the plugin list from the
[tjentic marketplace](https://github.com/tjentic/marketplace), so setup and CI
share one list. Run these commands from this template checkout or install the
command with `uv tool install .`.

```sh
uv run --locked repo-standards apply /path/to/project --workflow
uv run --locked repo-standards check /path/to/project --workflow
```

Pass `--select PLUGIN` to either command for a planned stack in an empty repo
or an opt-in plugin, such as `--select diesel`. Repeat the option for multiple
plugins. Names are plain plugin names from the marketplace's list. With
`--workflow`, setup writes a pinned CI caller and carries these choices into
future checks. File detection includes tracked and unignored working files at
any depth.

Applying writes the same selection for each host and preserves unrelated
settings:

| Host | File | Entries |
| --- | --- | --- |
| Claude Code | `.claude/settings.json` | `extraKnownMarketplaces.tjentic` and `enabledPlugins."<name>@tjentic"` |
| Codex | `.codex/config.toml` | `[marketplaces.tjentic]` and `[plugins."<name>@tjentic"]` |

A selected plugin's dependencies are enabled too, because Codex doesn't install
them: `--select diesel` also enables `rust`. A project never pins a version. It
uses the commit the marketplace pins. Applying also removes the old
per-publisher marketplaces and their plugins (`python@tjentic-python` and the
like), which the central marketplace replaces. A different source under the
name `tjentic` is reported for review. Each host retains its usual installation
and trust steps.

A plugin is selected from files when its `match` patterns in the marketplace's
`plugins.toml` fit one of the project's files, and otherwise by `--select`. The
list is data and carries no commands to execute.
[Plugin list](https://github.com/tjentic/marketplace/blob/main/plugins.toml) · [Repository skill](skills/new-repo/SKILL.md)

## Install the authoring skills

Add the tjentic marketplace and install this plugin in the host you use. Start a
fresh session in your project, then select `template:new-skill`.

**Claude Code**

```sh
claude plugin marketplace add tjentic/marketplace
claude plugin install template@tjentic --scope local
```

**Codex**

```sh
codex plugin marketplace add tjentic/marketplace
codex plugin add template@tjentic
```

The Codex install enables the plugin for your user. To scope it to one trusted
project, set `enabled = false` in the user config under
`[plugins."template@tjentic"]` and enable the same entry in the
project's `.codex/config.toml`.

To publish a new plugin, add it to the marketplace's
[`plugins.toml`](https://github.com/tjentic/marketplace/blob/main/plugins.toml),
not to a publisher's own marketplace. This repository publishes no marketplace
files.

## Check a plugin

Run the checker from this checkout against a plugin directory. Pass the
repository name explicitly when the checkout directory has a different name.

```sh
uv run --locked python skills/new-skill/scripts/check_skills.py /path/to/documentation-standards
```

For CI, check out the consumer and run the `tjentic/plugin-template` action
pinned to a reviewed commit. It checks all packaged skill names against the
actual GitHub repository name. The action fails for a missing skill entry point,
a mismatched manifest, or a skill name that repeats the namespace. It also fails
when a rule lives outside the skill that applies it: a file under
`standards/convention/`, or a skill linking to Markdown in the plugin outside
`skills/`. Write each convention in full in its own skill.
[Consumer workflow](skills/new-skill/assets/check-plugin.yml)

The action also checks the selected standards. Use the action input
`check-skills: false` in ordinary repositories, and `select` to name plugins
(one per line) that file detection cannot find.
