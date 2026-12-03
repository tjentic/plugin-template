---
name: plugin-scope
description: Use when deciding whether something is a standard at all, which publisher repository or plugin a new or changed standard, skill or rule belongs in, and whether it holds everywhere that plugin loads.
---

# Plugin scope

Owns where a rule is published and what each plugin may hold.

- A standard holds conventions and tasks. Anything that changes how the agent runs, such as stopping processes, reloading plugins, choosing lanes, merging or moving pins, belongs in the harness, and deterministic behaviour in code: the harness's, or a publisher's own check script.
- Put a rule in the publisher that owns its subject: a language's in its repository, how agents work in agent-standards, branching, commits, review and landing in dev-standards, requirements and design in design-standards, documentation in documentation-standards, and how standards are made in plugin-template. Rules for any employer go in `work`, and for the current employer only in the private `company`.
- Put in a plugin only rules true everywhere it loads. A generic plugin, such as `design`, `dev`, `documentation`, `agent` or a language's, names no harness, employer, product owner, wiki, team process or personal preference; it may say another plugin or the harness can add something. Rules for your own projects go in `personal`, and for one project in its `AGENTS.md`.
- Put a framework's conventions in a plugin in its language's repository, and create a new repository only for a subject no publisher covers.

```text
SeaORM conventions -> a seaorm plugin in rust-standards.
"Never kill a process by a pattern matching your own shell" -> the harness's process tool, not a skill.
"Link the product owner's PRD" -> work, not design.
```

## Check

Check that it is a convention or task, not harness behaviour; that it sits in the publisher owning its subject; and that it holds everywhere its plugin loads.
