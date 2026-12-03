---
name: placement
description: Use when deciding whether something is a standard at all, which publisher repository or plugin a new or changed standard, skill or rule belongs in, and whether it holds everywhere that plugin loads.
---

# Standards placement

Owns where a standard, skill or rule is published, and the purpose each plugin keeps.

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
  instruction files, into agent-standards, how a change is branched, committed, reviewed and landed into
  dev-standards, requirements and design before code into design-standards, documentation rules into
  documentation-standards, and how standards themselves are made into plugin-template. Generic skills for
  working at any employer, such as drafting a message to a person or writing a design on Confluence, go into
  work; only what is specific to the employer Tommy works at now goes into the private company publisher.
  How the agent's own run behaves is not a standard's subject; it is TJentic's, by the rule above. Source:
  Tommy, 2026-11-29, 2026-11-30 and 2026-12-02.
- Every plugin has one purpose and one audience, and holds only rules that are true everywhere it loads. A
  generic plugin, such as `design`, `dev`, `documentation`, `agent` or a language's, names no harness,
  employer, product owner, wiki, team process or personal preference. A rule true only at an employer goes in `work`,
  only at the current employer in the private `company`, only in your own projects in `personal`, and only in
  one project in that project's `AGENTS.md` or settings. A generic plugin may say that another plugin can
  raise a floor or name a place, or that the harness running the agent may offer a tool, without naming which. Why: a generic plugin loads in repositories whose
  owners never chose the setting-specific rule, and the first `design` plugin shipped employer PRD and
  approver rules that every session would have loaded. Source: Tommy, 2026-12-02 ("different plugins are
  designed for different purposes, don't add work stuff inside the design") and 2026-12-03 (`agent:mistakes`
  first shipped naming TJ's commands).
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
Rule found: at an employer, link the product owner's PRD instead of writing our own.
Not: in design:requirements, which loads everywhere.
Instead: work:designs, selected only in employer clones.
Instead: TJ's process tool stops a process by the ID it recorded, and TJ launches clients with pattern
kills disallowed.
```

## Check

First check that it is a convention or a task. If it changes or enhances how the agent itself runs, it belongs in TJentic, not in any publisher.

For a new or changed standard, skill or rule, choose the existing publisher that owns its subject. Then read each rule against every setting the plugin loads in, and move any that holds in only one of them to that setting's plugin.
