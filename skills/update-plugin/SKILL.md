---
name: update-plugin
description: Move a TJentic plugin repository to reviewed revisions of plugin-template and plugin-tools by updating its pinned CI actions, regenerating its hook bundle and adopting new plugin selections. Use when a check reports drift or when adopting current template or tooling changes.
---

# Update a plugin from the template

A plugin vendors nothing from this template. It pins this repository and
plugin-tools by commit in `.github/workflows/`. Choose a reviewed commit on
each repository's `main` and resolve its full hash.

```sh
git ls-remote https://github.com/tjentic/plugin-template.git main
git ls-remote https://github.com/tjentic/plugin-tools.git main
```

1. Replace every `tjentic/plugin-template` and `tjentic/plugin-tools` pin in the
   plugin's workflows, including the reusable `repository-standards.yml` and
   the `native-windows` action. Keep each full hash.
2. When the plugin has `hooks/hooks.json`, run `python bundle.py "$plugin"` from
   a plugin-tools checkout at the new commit and keep the generated files.
3. From a template checkout at the new commit, run `repo-standards apply`
   with the plugin's CI `--select` values. It adds selections that new marketplace
   plugins require, replaces old `@tjentic-<publisher>` entries with `@tjentic`,
   and preserves unrelated settings.
4. Run [template:check-plugin](../check-plugin/SKILL.md) at the same commits.

Review the diff and commit it as one change. Fix a defect in shared checks or
tooling in its own repository, then pin the fixed commit.
