# Plugin template

Create a skill for a TJentic plugin with `template:new-skill`. In Claude Code,
invoke `/template:new-skill`. In Codex, select `template:new-skill` from the
skill picker. Give it the target repository and the task the skill should cover.
[Create a skill](skills/new-skill/SKILL.md)

A repository named `documentation-standards` publishes the plugin
`documentation`. Its README skill is `documentation:repository-readme`.
The plugin manifest owns the namespace. The skill directory and the `name` in
its `SKILL.md` both use the task name.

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
[Example workflow](.github/workflows/skills.yml)
