---
name: placement
description: Use when deciding whether something is a standard at all, and which publisher repository, or which plugin inside one, a new standard, skill or rule belongs in.
---

# Standards placement

Owns where a new standard, skill or rule is published.

## Agreed

- First decide whether it is a standard at all. A standard holds conventions, the rules work must follow,
  and tasks, procedures such as review or design. Anything that changes or enhances how the agent itself
  runs, such as stopping processes, reloading plugins, choosing lanes, merging or moving pins, belongs in
  TJentic, never in a standard: a user who wants it runs TJ, and one who doesn't, doesn't get it.
  Deterministic behaviour is code, never a skill: TJentic's for the agent's working cycle, or a publisher's
  script for that publisher's own checks. Why: a skill only asks an agent to behave, and an agent that
  forgets it repeats the mistake; a tool behaves the same every time. Source: Tommy, 2026-11-30 ("if you
  want this harness modification ... that should be part of tjentic, if you dont want it, do not use it.
  shouldnt be part of standards").
- A standard then goes into the existing publisher repository that owns its language or subject: language
  rules into that language's standards repository, conventions for how agents work, such as naming and
  instruction files, into agent-standards, review procedure into dev-standards, documentation rules into
  documentation-standards, and how standards themselves are made into plugin-template. Generic skills for
  working at any employer, such as drafting a message to a person or writing a design on Confluence, go into
  work; only what is specific to the employer Tommy works at now goes into the private company publisher.
  How the agent's own run behaves is not a standard's subject; it is TJentic's, by the rule above. Source:
  Tommy, 2026-11-29 and 2026-11-30.
- A language's standards stay in that language's repository: a framework's conventions, such as SeaORM or
  Tauri, are a plugin inside it, never a repository of their own. A genuinely new subject, such as a language
  no publisher covers, gets a new repository. Why: each publisher keeps one release history, CI and packaging,
  and a project selects only the plugins it uses. Source: Tommy, 2026-11-29 ("all Rust standards stay in Rust
  ... if we need genuine new repos then yes add them").
- A rule only one project needs stays in that project's `AGENTS.md`. Source: TJentic migration plan.

```text
SeaORM entity and migration conventions -> a seaorm plugin in rust-standards, selected by projects using SeaORM.
Not a new seaorm-standards repository. C++ standards, which no publisher covers yet -> a new repository.
Rule found: never stop a process by a pattern that also matches your own shell.
Not: an agent:process-control skill.
Instead: TJ's process tool stops a process by the ID it recorded, and TJ launches clients with pattern
kills disallowed.
```

## Check

First check that it is a convention or a task. If it changes or enhances how the agent itself runs, it belongs in TJentic, not in any publisher.

For a new standard, skill or rule, choose the existing publisher that owns its subject.
