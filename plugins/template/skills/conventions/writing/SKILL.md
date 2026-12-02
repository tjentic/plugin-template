---
name: writing
description: Use when writing or editing the text of a skill, or reviewing it for length.
---

# Writing a skill

Owns how a skill's text is written.

Use the fewest words that carry the rules. State what the skill requires or allows, so the right way makes the wrong ways obvious, and add one short concrete example instead of more explanation. Keep a line only if it adds a constraint a competent agent would not follow anyway. Why: every line costs tokens on every load, and a long list of prohibitions buries the rule. Source: Tommy, 2026-12-02.

```text
Instead of: Don't add aliases, shims, fallbacks or old names.
Write: Replace the old name outright, in the same change.
```

## Check

Check that each line adds a constraint, that rules are stated positively, and that an example replaces any paragraph of explanation.
