# Read fenced code blocks with a Markdown parser

| Fact | Value |
| --- | --- |
| Status | Proposed 4 Dec 2026 |
| Level | Brief: a new dependency and a change to what the published skill check accepts |
| Owner | Tommy |
| Changes | `check_skills.py`, `src/repo_standards/skill_names.py`, `markdown-it-py` |
| Links | [tjentic/plugin-template#34](https://github.com/tjentic/plugin-template/pull/34) |

### In 30 seconds

- The harness-name and outside-link checks skip fenced code blocks, which a regex found by hand.
- They now take each block's line range from `markdown-it-py`, as GitHub reads Markdown.
- A fence with no closing fence is reported and its text is still checked.

---

## 1. Requirements

| Part | Content |
| --- | --- |
| Problem | A hand-written pattern for fences disagreed with Markdown parsers on some inputs, and both checks depend on it. |
| For | Contributors to every plugin repository, whose CI runs the check. |
| Goals | Both checks skip exactly the text a Markdown parser treats as fenced code. A fence that never closes is reported. |
| Non-goals | Any other change to the checks. |
| Constraints | The check runs in each repository's CI from a locked environment. |
| Done when | A link or `tj` command inside a closed fence is not reported, including a fence in a list item or inside a tag block. Text after the fence is still checked. A fence that never closes is reported. |
| Blast radius | B1 yes. B2 and B4 yes: every repository's CI runs the check. B3 and B5 no. Level: brief. |
| Open questions | None. |

---

## 2. Design

| Question | Answer |
| --- | --- |
| Parser | `markdown-it-py` in CommonMark mode with `html_block` off, so a tag around a fence doesn't hide it. |
| What is blanked | The lines of each `fence` token that a closing fence ends. Line numbers hold. |
| Unclosed fence | Reported as a problem, and its lines stay in the text both checks read. |
| Dependency | `markdown-it-py`, the lower bound `uv add` writes, locked in `uv.lock`. |

Python checklist: modules and tests answered above; the distribution, public API, types, errors and entry point are unchanged.

---

## 3. Tests

| Case | Result |
| --- | --- |
| A fence in a list item holds a link | No link finding |
| A fenced `tj` command inside `<example>` or `<details>` | No harness finding |
| Prose after such a block names TJentic | A harness finding on its line |
| A four-backtick fence closed by three backticks | A close-the-fence finding, and the text is still checked |
