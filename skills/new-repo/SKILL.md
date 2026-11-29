---
name: new-repo
description: Set up a new repository with the contributor standards selected by its intended stacks, and add the same check to CI. Use this when starting a repository or adopting standards in an existing one.
---

# Set up repository standards

Work in the requested repository. For an empty checkout, establish what it
will contain from the assignment. Choose plugins from the
[tjentic marketplace's list](https://github.com/tjentic/marketplace/blob/main/plugins.toml),
which the command reads when it runs. A plugin without `match` patterns is
available by explicit selection.

Run the installed template's command with uv. Resolve the template root two
directories above this skill. Repeat `--select <plugin>` for intended stacks
whose files do not exist yet, using the plain plugin name such as `rust` or
`diesel`. The command detects stacks with existing files and enables each
selected plugin's dependencies too.

```sh
uv run --isolated --locked --project "$template_root" repo-standards apply "$repo" --workflow
uv run --isolated --locked --project "$template_root" repo-standards check "$repo" --workflow
```

Review the changes to both native plugin sections: each plugin is
`<name>@tjentic`, and the project holds no version pin. The command also removes
the old per-publisher marketplaces (`python@tjentic-python` and the like). The
generated workflow passes the same explicit selections to CI. For a repository
with an existing standards job, omit `--workflow` and keep its `select` input
aligned. Plugin publishers can use the combined
[skill workflow](../new-skill/assets/check-plugin.yml).
In a trusted checkout, follow the host's project installation and hook review
prompts and check that a selected rule reaches a fresh session.
