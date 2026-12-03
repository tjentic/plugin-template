---
name: new-plugin
description: Create a TJentic plugin, either inside an existing publisher or as a new publisher repository, with one stated purpose, and list it in the marketplace.
---

# Create a plugin

1. **Decide its purpose and audience.** Write one sentence saying what the plugin is for and where it loads: everywhere, at any employer, at the current employer only, in your own projects, or with one stack or framework. Apply [template:plugin-scope](../../conventions/plugin-scope/SKILL.md) to every rule you plan to put in it, and move any rule that doesn't hold everywhere the plugin loads to the plugin for that setting. Why: a plugin's purpose decides which rules belong in it, and a generic plugin that carries one setting's rules loads them where nobody chose them. Source: Tommy, 2026-12-02.
2. **Choose its home.** Put it in the publisher that owns its subject, at `plugins/<plugin>/`. Create a new publisher repository only for a subject no publisher covers, as plugin-scope says. Name the plugin by its subject as [template:naming](../../conventions/naming/SKILL.md) says, and a new repository `<plugin>-standards`. Why: one publisher per subject keeps one release history and CI. Source: Tommy, 2026-11-29.
3. **Lay it out.** Create `plugins/<plugin>/.claude-plugin/plugin.json` and `plugins/<plugin>/.codex-plugin/plugin.json` with the same `name` and `description`, each listing `"skills": ["./skills/conventions/", "./skills/tasks/"]`, then make each skill with [template:new-skill](../new-skill/SKILL.md), written as [template:writing](../../conventions/writing/SKILL.md) says. The README and `AGENTS.md` open with the purpose sentence from step 1. Why: a later contributor checks a new rule against that sentence. Source: Tommy, 2026-12-02.
4. **For a new repository**, end with what every other publisher has: the plugin-template CI caller, the Renovate preset, both clients' settings, `.tjentic/config.toml` with its merge grant, and a default-branch ruleset requiring the CI check. Copy them from an existing publisher; their setup is a gap for a command to close, not a judgement. Why: every publisher is checked and merged the same way. Source: Tommy, 2026-12-02.
5. **List it** in the marketplace's `plugins.toml` with its repository, `path`, `dependencies` and `match`, as that repository's guide to adding a plugin says, once the plugin is on its publisher's default branch.
6. **Check it.** Run the package checker as [template:new-skill](../new-skill/SKILL.md) says, and check that a fresh session in a repository that selects it lists its skills.

## Check

Check that the README states one purpose and audience, that no rule in the plugin holds in only some of the settings it loads in, that both manifests agree, that the checker passes, and that the marketplace lists it.
