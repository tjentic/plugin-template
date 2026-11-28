---
name: new-skill
description: Create a reusable skill in a TJentic plugin, choose its published name, and verify that Claude Code and Codex can load it.
---

# Create a skill

Start with the task the user wants to repeat. Inspect the target plugin for a
skill that already owns that task. For a new skill, write its full invocation
once before creating files. For example, a repository README review in
`documentation-standards` belongs at `documentation:repository-readme`.

Use the domain as the plugin manifest's `name` and the task as the skill's
`name`. Strip the repository suffix `-standards` from a standards plugin's
namespace. Keep the namespace consistent across host manifests and marketplace
entries. Preserve Git repository URLs and language package names.

Create `skills/<task>/SKILL.md` with YAML frontmatter. Set `name` to the directory
name and describe when the skill applies. Write the instructions the agent needs
for that task. Link reusable references relative to the installed skill. Keep a
single copy of the convention in its owning package.

When the repository contains Python (including hook scripts and tests), merge
the Python plugin selection and marketplace into both native project configs.
Preserve the project's other plugins. The Python publisher maintains the
[Claude settings](https://github.com/tjentic/python-standards/blob/main/.claude/settings.json)
and [Codex settings](https://github.com/tjentic/python-standards/blob/main/.codex/config.toml).
Install the plugin in a trusted contributor checkout, accept the host's hook
review, and check that a fresh session receives a Python convention. Test a
separate consumer to confirm that installing the new plugin respects that
consumer's own selections.

For a new TJentic plugin repository, install the [consumer CI workflow](assets/check-plugin.yml)
in `.github/workflows/` so the same check runs for later contributors. If the target
already checks its plugin, keep its workflow and update the pinned action as needed.

Run the [package checker](scripts/check_skills.py) against the target checkout
using this template's locked uv project. Install the candidate in a disposable
consumer. Verify its qualified name in Codex's skill picker and Claude Code's
slash commands, then invoke it and check that the host receives its body. For
a renamed skill, update installation examples and check an unselected consumer.
