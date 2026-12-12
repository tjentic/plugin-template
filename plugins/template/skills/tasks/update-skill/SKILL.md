---
name: update-skill
description: Use when changing, moving, renaming or removing a skill in a TJentic plugin, including its description, rules or links.
---

# Update a skill

1. **Read the plugin's purpose** in its README, and the whole skill.
2. **Place each changed rule** by [template:plugin-scope](../../conventions/plugin-scope/SKILL.md): a rule that holds in only some of the settings the plugin loads in goes to that setting's plugin, and the skill links to nothing setting-specific.
3. **Keep one home.** Search every publisher for the rule's subject, change the skill that owns it, and make the others link to it.
4. **Write the change** as [template:writing](../../conventions/writing/SKILL.md) says, and update the skill's Check and its examples to match.
5. **Re-describe when it loads.** When the change moves what the skill covers, or touches its description, list the moments it must and must not load in, rewrite the description from that list and test it in both hosts, as step 5 of [template:new-skill](../new-skill/SKILL.md) says.
6. **Move, rename or remove in one cutover.** Update the README table, both manifests if a folder changes, every skill and publisher that names it, and the marketplace's `dependencies` when a rule moves to another plugin. Name a renamed skill as [template:naming](../../conventions/naming/SKILL.md) says, and replace the old name outright. Find every caller with `git grep` across the publishers before opening the pull request.
7. **Check it** as [template:new-skill](../new-skill/SKILL.md) says.

## Check

Check that every changed rule holds everywhere its plugin loads, that each changed rule lives in one skill and is linked elsewhere, that no file in any publisher still names a moved or removed skill, and that a changed scope or description was re-tested in both hosts.
