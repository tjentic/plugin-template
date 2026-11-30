---
name: new-skill
description: Create a reusable skill in a TJentic plugin, choose its published name, and verify that Claude Code and Codex can load it.
---

# Create a skill

Start with the task the user wants to repeat. Inspect the target plugin for a
skill that already owns that task. For a new skill, write its full invocation
once before creating files. For example, a repository README review in
`documentation-standards` belongs at `documentation:repository-readme`.

First use [template:placement](../placement/SKILL.md) to decide whether it is a
standard at all and which publisher owns it. Put a new standard in the existing
publisher repository that owns its language or subject. A framework's
conventions, such as SeaORM, SQLx or Tauri, form a plugin inside its language's
standards repository, for example `seaorm` in `rust-standards`. Never create a
repository for it. Add it to the list in
[tjentic/marketplace](https://github.com/tjentic/marketplace/blob/main/plugins.toml)
with its repository, its `path` such as `plugins/seaorm`, its `dependencies`,
and `match` patterns only when file names can identify it. That one list is how
projects select the plugin and how both hosts install it. Don't add a
marketplace file to the publisher.

Use the domain as the plugin manifest's `name` and the task as the skill's
`name`. Strip the repository suffix `-standards` from a standards plugin's
namespace. Keep the namespace consistent across host manifests and marketplace
entries. Preserve Git repository URLs and language package names.

Create `skills/<task>/SKILL.md` with YAML frontmatter. Set `name` to the directory
name and describe when the skill applies. Write the instructions the agent needs
for that task.

Write each convention in full in the one skill that applies it, named by its
subject, such as `rust:error-handling`. That `SKILL.md` is the rule's only
home: a host loads only the skill's body and reads a linked file only if the
model chooses to, so a skill that points to a rule elsewhere can be skipped. Put
the checks for the rule after its text in the same skill. Give each convention
its own skill instead of an umbrella skill that lists several. Never add
`standards/convention/`. A skill may link to sibling skills and to files in its
own directory. To send a convention at session start as well, name its skill in
the plugin's `SessionStart` hook, as [template:new-hook](../new-hook/SKILL.md)
describes.

Use [template:new-repo](../new-repo/SKILL.md) to select contributor standards
for the repository's implementation, hooks and tests. Check that a fresh
contributor session receives a selected convention and that an unrelated
consumer keeps its own plugin selections.

For a new TJentic plugin repository, install the [consumer CI workflow](assets/check-plugin.yml)
in `.github/workflows/` so the same check runs for later contributors. If the target
already checks its plugin, keep its workflow and update the pinned action as needed.

Run the [package checker](scripts/check_skills.py) against the target checkout
using this template's locked uv project. Install the candidate in a disposable
consumer. Verify its qualified name in Codex's skill picker and Claude Code's
slash commands, then invoke it and check that the host receives its body. For
a renamed skill, update installation examples and check an unselected consumer.
