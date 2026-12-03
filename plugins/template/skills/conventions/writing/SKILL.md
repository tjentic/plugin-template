---
name: writing
description: Use when writing or editing the text of a skill, or reviewing it for length.
---

# Writing a skill

Owns how a skill's text is written.

Use the fewest words that carry the rules. State what the skill requires or allows, so the right way makes the wrong ways obvious, and add one short concrete example instead of more explanation. Keep a line only if it adds a constraint a competent agent would not follow anyway. Why: every line costs tokens on every load, and a long list of prohibitions buries the rule. Source: Tommy, 2026-12-02.

A rule's source is the owner's decision, an upstream contract or evidence such as an incident. Another project's rule, such as TJ Agents', is only a lead: check it against the owner's current rules and keep it only when they agree, citing what it agrees with. Why: copied rules carried TJ Agents' wrong design into the standards unchecked. Source: Tommy, 2026-12-03.

```text
Instead of: Don't add aliases, shims, fallbacks or old names.
Write: Replace the old name outright, in the same change.
```

## Check

Check that each line adds a constraint, that each rule's source is the owner, a contract or evidence rather than another project alone, that rules are stated positively, and that an example replaces any paragraph of explanation.
