---
name: check-plugin
description: Check a TJentic plugin repository's published skill names, manifests, selected contributor standards and packaged hooks with the same checks its CI runs. Use when asked whether a plugin conforms or before delivering a structural change to one.
---

# Check a plugin

Run the checks from this template's locked uv project against the target
checkout. Resolve the template root two directories above this skill. Pass the
GitHub repository name when the checkout directory has another name, and the
same `--catalog` and `--select` values as the plugin's CI.

```sh
uv run --isolated --locked --project "$template_root" python \
  "$template_root/skills/new-skill/scripts/check_skills.py" "$plugin" \
  --repository-name rust-standards
```

It prints each published identity, such as `rust:review`. It fails for a
missing `skills/<task>/SKILL.md`, a manifest whose namespace differs from the
repository, a skill name that differs from its directory or repeats the
namespace, a file under `standards/convention/`, a skill that links to Markdown
in the plugin outside `skills/` instead of holding the rule itself, or missing
contributor-standards selections. Fix a missing selection
with the `repo-standards apply` command it prints.

When the plugin has `hooks/hooks.json`, also run the bundle check from the
plugin-tools checkout at the revision the plugin's CI pins. Change hooks with
[template:new-hook](../new-hook/SKILL.md).

```sh
python bundle.py --check "$plugin"
```

Confirm that the plugin's CI runs both checks: the
[consumer workflow](../new-skill/assets/check-plugin.yml) for skills and
standards, and the `tjentic/plugin-tools` action for hooks. Review skill content
and host loading as [template:new-skill](../new-skill/SKILL.md) describes. The
checks do not judge instructions.
