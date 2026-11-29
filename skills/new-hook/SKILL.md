---
name: new-hook
description: Add or change a Claude Code or Codex command hook in a TJentic plugin so it fails open, stays fast, denies only a proven violation and ships through the plugin-tools launcher for both hosts. Use before writing or changing a plugin hook.
---

# Add a hook

A hook runs on every matching session start, prompt or tool call. A broken or
slow hook breaks every session that loads the plugin. Use a hook only when
nothing else can do the job.

| Need | Use instead of a new hook |
|---|---|
| Conventions the agent follows | a skill the agent loads when relevant |
| A convention's full text in every session | plugin-tools' `load_markdown.py` on `SessionStart`, naming the convention's skills |
| Enforcing a rule | lint, type checks and tests in CI |
| Forbidding a command or path | native permission deny rules |

## Rules

1. **Deny only a proven violation.** A `PreToolUse` hook may return
   `"permissionDecision": "deny"` for one tool call when a cheap, exact check
   proves the call breaks an invariant. Its reason says what to change. It never
   blocks a prompt, never emits `"decision": "block"`, never exits 2 and never
   denies because of an error or an uncertain result. Tell the user with
   `systemMessage` and the model with `hookSpecificOutput.additionalContext`.
2. **Fail open.** On any error, exit 0 with no output.
3. **Stay fast.** Target under one second. Never touch the network, install
   anything or spawn `claude` or `codex`. Start long work detached and report
   it from a later event.
4. **One behavior for both hosts.** Register the hook once in `hooks/hooks.json`.
   The bundler derives the Codex manifest from it.

## Package it

Follow [plugin-tools' packaging guide](https://github.com/tjentic/plugin-tools#package-a-hook).
Put the script under `hooks/` and register the packaged launcher with the
script as its arguments.

```json
{
  "hooks": {
    "PreToolUse": [{
      "matcher": "Write",
      "hooks": [{
        "type": "command",
        "command": "${CLAUDE_PLUGIN_ROOT}/hooks/bin/tj_hook",
        "args": ["--", "python", "-I", "${CLAUDE_PLUGIN_ROOT}/hooks/skill_name.py"]
      }]
    }]
  }
}
```

This script denies a skill whose `name` differs from its directory and fails open on anything it cannot read.

```python
import json
import re
import sys
from pathlib import PurePath


def main() -> int:
    try:
        tool = json.load(sys.stdin)["tool_input"]
        path = PurePath(tool["file_path"])
        found = re.search(r"^name: *(\S+)", tool["content"], re.MULTILINE)
    except Exception:
        return 0
    if path.name == "SKILL.md" and found and found[1] != path.parent.name:
        decision = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"Set name to {path.parent.name}.",
        }
        print(json.dumps({"hookSpecificOutput": decision}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

From the plugin-tools checkout at the revision the plugin's CI pins, run
`python bundle.py <plugin>` and commit the generated files. Add
`tjentic/plugin-tools` at that revision to the plugin's CI.

## Test it

Keep tests in the plugin's `tests/` so they do not ship. Feed each event the
hook handles. Assert exit code 0, no `decision` in the output, and
`permissionDecision` only for the violating input. Run `python bundle.py --check
<plugin>`. Install the plugin in a disposable consumer, review the hook in
Codex's `/hooks`, and confirm the behavior on both hosts. For Windows behavior,
use plugin-tools' `native-windows` action.
