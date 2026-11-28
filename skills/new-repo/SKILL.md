---
name: new-repo
description: Set up a new repository with the contributor standards selected by its intended stacks, and add the same check to CI. Use this when starting a repository or adopting standards in an existing one.
---

# Set up repository standards

Work in the requested repository. For an empty checkout, establish what it
will contain from the assignment. Choose entries from the project's chosen
catalog. Use the [bundled catalog](../../src/repo_standards/catalog.toml)
when the team uses this plugin's defaults. A catalog entry without file
patterns is available by explicit selection.

Run the installed template's command with uv. Resolve the template root two
directories above this skill. Add `--catalog <path>` for another team's
catalog and repeat `--select <entry>` for intended stacks whose files do not
exist yet. The command detects stacks with existing files.

```sh
uv run --isolated --locked --project "$template_root" repo-standards apply "$repo" --workflow
uv run --isolated --locked --project "$template_root" repo-standards check "$repo" --workflow
```

Review the changes to both native plugin sections. The generated workflow passes the same catalog and explicit selections to CI.
Keep a custom CI catalog in the repository. For a repository with an existing
standards job, omit `--workflow` and keep its policy inputs aligned. Plugin publishers can use the combined
[skill workflow](../new-skill/assets/check-plugin.yml).
In a trusted checkout, follow the host's project installation and hook review
prompts and check that a selected rule reaches a fresh session.
