---
name: update-skill
description: Change, move, rename or remove a skill in a TJentic plugin while keeping its plugin's purpose, one home per rule and every link to it.
---

# Update a skill

1. **Read the plugin's purpose** in its README, and the whole skill. Why: a change is judged against what the plugin is for, not only against the request. Source: Tommy, 2026-12-02.
2. **Place each changed rule.** Apply [template:plugin-scope](../../conventions/plugin-scope/SKILL.md) to every rule the change adds or rewrites. A rule that holds in only some of the settings the plugin loads in goes to that setting's plugin, and this skill links to nothing setting-specific. Why: rules drift into the wrong plugin one edit at a time. Source: Tommy, 2026-12-02.
3. **Keep one home.** Search every publisher for the rule's subject. Change the skill that owns it, and make the others link to it instead of repeating it. Why: a second copy drifts. Source: TJ Agents core engineering:docs.
4. **Give each rule its reason and source**, write the change as [template:writing](../../conventions/writing/SKILL.md) says, and update the skill's Check and its examples to match.
5. **Move, rename or remove in one cutover.** Update the README table, both manifests if a folder changes, every skill and publisher that names it, and the marketplace's `dependencies` when a rule moves to another plugin. Name a renamed skill as [template:naming](../../conventions/naming/SKILL.md) says. Leave no alias. Find every caller with `git grep` across the publishers before you open the pull request. Why: a stale name loads a rule that no longer exists or hides the new one. Source: Tommy, 2026-12-02.
6. **Check it** as [template:new-skill](../new-skill/SKILL.md) says.

## Check

Check that every changed rule holds everywhere its plugin loads, that it lives in one skill and is linked elsewhere, that each has a reason and a source, and that no file in any publisher still names a moved or removed skill.
