---
name: writing
description: Use when writing, editing or reviewing any SKILL.md text, including its description, or checking a skill's length.
---

# Writing a skill

Owns how a skill's text is written.

Write only the rules, in the fewest words. Keep a line only if it adds a constraint a competent agent would not follow anyway. State what to do. A prohibition critical enough to state is an invariant: enforce it in a check or the agent's tooling instead. Add an example or code snippet only where it says something in fewer words than prose. Reasons, sources and dates go in the commit and pull request, never the skill.

```text
Instead of: Don't add aliases, shims, fallbacks or old names.
Write: Replace the old name outright.
```

## Check

Check that every line is an example, or a rule adding a constraint a competent agent would not otherwise follow, with no reason, source or date.
