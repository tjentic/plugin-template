# Plugin template

Create a skill for a TJentic plugin with `template:new-skill`. In Claude Code,
invoke `/template:new-skill`. In Codex, select `template:new-skill` from the
skill picker. Give it the target repository and the task the skill should cover.
[Create a skill](skills/new-skill/SKILL.md)

A repository named `documentation-standards` publishes the plugin
`documentation`. Its README skill is `documentation:repository-readme`.
The plugin manifest owns the namespace. The skill directory and the `name` in
its `SKILL.md` both use the task name.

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
repository. The CLI uses the same catalog for setup and CI. Run these commands
from this template checkout or install the command with `uv tool install .`.

```sh
uv run --locked repo-standards apply /path/to/project --workflow
uv run --locked repo-standards check /path/to/project --workflow
```

Pass `--select ENTRY` to either command for a planned stack in an empty repo
or an opt-in standard. Repeat the option for multiple entries. With `--workflow`, setup writes a pinned CI caller and carries these choices into future checks. A custom CI catalog must be checked into that project.
File detection
includes tracked and unignored working files at any depth. Applying adds the
required project selections for Claude Code and Codex and preserves unrelated
settings. A conflicting marketplace source is reported for review. Each host
retains its usual installation and trust steps.

The default catalog maps Python and Rust to their publishers and offers the
Diesel, SeaORM and SQLx plugins, and the documentation and learning plugins, by
explicit selection. An entry without patterns is
never detected from files. Pass
`--catalog /path/to/team.toml` to use another team's policy. Each standard
names a fully qualified plugin and optional case-sensitive path patterns
(`PurePosixPath.match` semantics). Each marketplace supplies its native Claude
source and Codex source table. Multiple standards can share a marketplace.
The catalog is data and carries no commands to execute.
[Default catalog](src/repo_standards/catalog.toml) · [Repository skill](skills/new-repo/SKILL.md)

## Install the authoring skills

Register this repository as a marketplace and install its plugin in the host
you use. Start a fresh session in your project, then select `template:new-skill`.

**Claude Code**

```sh
claude plugin marketplace add tjentic/plugin-template
claude plugin install template@tjentic-template --scope local
```

**Codex**

```sh
codex plugin marketplace add https://github.com/tjentic/plugin-template.git
codex plugin add template@tjentic-template
```

The Codex install enables the plugin for your user. To scope it to one trusted
project, set `enabled = false` in the user config under
`[plugins."template@tjentic-template"]` and enable the same entry in the
project's `.codex/config.toml`.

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

The action also checks catalog-selected standards. Use the action input
`check-skills: false` in ordinary repositories and `catalog` to supply a
custom catalog path in the checkout.
