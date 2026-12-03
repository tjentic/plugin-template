---
name: new-skill
description: Use when creating a skill in a TJentic plugin, to choose its published name, write it as the checker requires and verify that Claude Code and Codex can load it.
---

# Create a skill

Start with the task the user wants to repeat. Inspect the target plugin for a
skill that already owns that task. For a new skill, write its full invocation
once before creating files. For example, a repository README review in
`documentation-standards` belongs at `documentation:repository-readme`.

First use [template:plugin-scope](../../conventions/plugin-scope/SKILL.md) to decide whether it is a
standard at all and which publisher owns it, and check each rule holds everywhere
the target plugin loads. A new plugin is [template:new-plugin](../new-plugin/SKILL.md),
and changing an existing skill is [template:update-skill](../update-skill/SKILL.md). Put a new standard in the existing
publisher repository that owns its language or subject. A framework's
conventions, such as SeaORM, SQLx or Tauri, form a plugin inside its language's
standards repository, for example `seaorm` in `rust-standards`. Never create a
repository for it. Add it to the list in
[tjentic/marketplace](https://github.com/tjentic/marketplace/blob/main/plugins.toml)
with its repository, its `path` (every plugin is at `plugins/<plugin>`, such as
`plugins/seaorm`), its `dependencies`,
and `match` patterns only when file names can identify it. That one list is how
projects select the plugin and how both hosts install it. Don't add a
marketplace file to the publisher.

Use the domain as the plugin manifest's `name` and the task as the skill's
`name`, chosen as [template:naming](../../conventions/naming/SKILL.md) says. Write its text as [template:writing](../../conventions/writing/SKILL.md) says. Strip the repository suffix `-standards` from a standards plugin's
namespace. Keep the namespace consistent across host manifests and marketplace
entries. Preserve Git repository URLs and language package names.

Decide whether it is a convention or a task. A convention is a rule work
follows and opens with `Owns …`. A task is a procedure that needs judgement,
such as review or design. Create `plugins/<plugin>/skills/conventions/<name>/SKILL.md` or
`plugins/<plugin>/skills/tasks/<name>/SKILL.md`, never anywhere else and never deeper: Claude
Code finds nothing nested further. Give a family member a
prefixed name (`errors-carriers`), not a subfolder. Keep deterministic steps out of the skill:
a task may ship them as `scripts/` beside its `SKILL.md`, and anything that
changes how the agent runs belongs in TJentic.

The frontmatter holds only `name` and `description`. Set `name` to the
directory name and describe when the skill applies, such as `Use when …`. Write
the instructions the agent needs for that task. End every skill
with a `## Check` section. If the README has a table of the plugin's skills, add
the skill's row.

List each folder the plugin uses in both of its manifests,
`plugins/<plugin>/.claude-plugin/plugin.json` and
`plugins/<plugin>/.codex-plugin/plugin.json`:
`"skills": ["./skills/conventions/", "./skills/tasks/"]`. Claude Code adds the
listed folders to `skills/`, while Codex then reads only the listed folders, so
a folder missing from either manifest is silently skipped. A publisher with
several plugins, such as a framework beside its language, gives each its own
folder under `plugins/`. Never put a plugin or a skill at the repository root.

Write each convention in full in the one skill that applies it, named by its
subject, such as `rust:error-handling`. That `SKILL.md` is the rule's only
home: a host loads only the skill's body and reads a linked file only if the
model chooses to, so a skill that points to a rule elsewhere can be skipped. A
convention opens with `Owns …` and ends with `## Check`, the checks for its
rules. Give each convention
its own skill instead of an umbrella skill that lists several. Never add
`standards/convention/`. A skill may link to sibling skills and to files in its
own directory.

A language repository publishes a convention for each of code-style, naming,
project-layout, domain-design, error-handling, testing, toolchain and
dependency-selection. The check warns about each one it lacks.

Select contributor standards for the repository's implementation with the
template's command, and select `template` too: the checker fails a publisher
whose client settings don't select it. Resolve the template root five directories above this
skill. Check that a fresh contributor session receives a selected convention and
that an unrelated consumer keeps its own plugin selections.

```sh
uv run --isolated --locked --project "$template_root" repo-standards apply "$repo" --workflow
uv run --isolated --locked --project "$template_root" repo-standards apply "$repo" --select template
```

For a new TJentic plugin repository, install the [consumer CI workflow](assets/check-plugin.yml)
in `.github/workflows/` so the same check runs for later contributors. If the target
already checks its plugin, keep its workflow and update the pinned action as needed.

Run the [package checker](scripts/check_skills.py) against the target checkout
using this template's locked uv project. Install the candidate in a disposable
consumer. Verify its qualified name in Codex's skill picker and Claude Code's
slash commands, then invoke it and check that the host receives its body. For
a renamed skill, update installation examples and check an unselected consumer.

## Check

Run the package checker and fix every error it reports. Then check that the
skill's name says its subject, that its description says when it applies, and
that a fresh session in both hosts lists and loads it.
