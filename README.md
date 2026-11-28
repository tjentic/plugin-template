# Plugin template

Create a skill for a TJentic plugin with `template:new-skill`. In Claude Code,
invoke `/template:new-skill`. In Codex, select `template:new-skill` from the
skill picker. Give it the target repository and the task the skill should cover.
[Create a skill](skills/new-skill/SKILL.md)

A repository named `documentation-standards` publishes the plugin
`documentation`. Its README skill is `documentation:repository-readme`.
The plugin manifest owns the namespace. The skill directory and the `name` in
its `SKILL.md` both use the task name.

## Install the authoring skill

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
a mismatched manifest, or a skill name that repeats the namespace.
[Consumer workflow](skills/new-skill/assets/check-plugin.yml)

For a repository with Python source, stubs, or a Python project file, the
checker also requires `python@tjentic-python` to be enabled in both native
project plugin sections. This applies to Python used in hooks, tools and tests.
The checked-in settings in this template provide a starting point.
[Claude settings](.claude/settings.json) · [Codex settings](.codex/config.toml)
