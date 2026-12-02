---
name: naming
description: Use when naming or renaming a skill or a plugin, or reviewing one's name.
---

# Skill and plugin names

Owns how a skill or plugin is named.

- Name a skill with one plain, generic word for what it covers, such as `migrations` or `naming`. Use a hyphenated name only when the plugin has two skills that one word can't tell apart, such as `code-style` beside `code-excerpts`. Why: a compound that describes the advice, such as `migration-baselines`, `one-cutover` or `proportionate-implementation`, reads as a sentence, is hard to remember and type, and says less than the word for its subject. Source: Tommy, 2026-12-02.
- Name a plugin by its subject, a single word where one covers it. The plugin manifest's `name` is the namespace, so a skill name never repeats it.
- Keep the skill's folder and its `name` equal. A rename follows [template:update-skill](../../tasks/update-skill/SKILL.md).

```text
personal:migrations, not personal:migration-baselines.
personal:interfaces, not personal:one-cutover.
rust:code-style beside rust:code-excerpts, because `code` alone can't tell them apart.
```

## Check

Check that each skill name is one plain word, or a hyphenated name only beside a sibling that one word can't tell from it, and that the plugin name is the subject's plain word.
