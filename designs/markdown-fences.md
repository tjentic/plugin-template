# Read fenced code blocks with a Markdown parser

| Fact | Value |
| --- | --- |
| Status | Proposed 4 Dec 2026. The change merges with the pull request, so Tommy's acceptance is still due |
| Level | Brief: a new dependency and a change to what the published skill check accepts |
| Owner | Tommy |
| Changes | `src/repo_standards/skill_names.py`, `markdown-it-py`, the README's failure list |
| Links | [tjentic/plugin-template#34](https://github.com/tjentic/plugin-template/pull/34) |

### In 30 seconds

- The harness-name and outside-link checks skip fenced code blocks, which a regex found by hand.
- They now take each block's line range from `markdown-it-py`.
- A fence with no closing fence is reported, and its text is still checked.

---

## 1. Requirements

| Part | Content |
| --- | --- |
| Problem | The regex hid prose from both checks. For example, "```` ```x``` and `tj handoff` ````" on one line followed later by a fenced block was blanked whole, so the `tj` command passed. |
| For | Contributors to every plugin repository, whose CI runs the check. |
| Goals | Both checks skip the text a Markdown parser treats as fenced code and read the rest. A fence that never closes is reported. |
| Non-goals | Any other change to the checks. |
| Constraints | The check runs in each repository's CI from a locked environment. |
| Done when | A link or `tj` command inside a closed fence is not reported, including a fence in a list item or inside a tag block. Text after the fence is still checked. A fence that never closes is reported. |
| Blast radius | B1 yes. B2 and B4 yes: every repository's CI runs the check. B3 and B5 no. Level: brief. |
| Open questions | None. |

---

## 2. Design

| Question | Answer |
| --- | --- |
| Parser | `markdown-it-py` in CommonMark mode with `html_block` off, so a fence inside a tag such as `<details>` stays a fence. A fence marker inside an HTML comment or `<pre>` also counts as a fence: an accepted limit. |
| What is blanked | The lines of each `fence` token that a closing fence ends, so line numbers hold. A block is closed when its line range is two lines longer than its content. |
| Unclosed fence | Reported, and its lines stay in the text both checks read. |
| Dependency | `markdown-it-py`, the lower bound `uv add` writes, locked in `uv.lock`. |

| Package compared | Release | Result |
| --- | --- | --- |
| `markdown-it-py` | 4.3.0, 10 Nov 2026 | Each `fence` token carries its line range. Chosen |
| `mistune` | 3.4.0, 19 Oct 2026 | The tree has no line range for a block |
| `marko` | 2.2.5, 27 Oct 2026 | The tree has no line range for a block |
| `commonmark` | 0.9.2, 28 May 2026 | Deprecated by its README in favour of `markdown-it-py` |

Python checklist: modules are the private `_fences`, `_prose_lines` and `_unclosed_fences` in `skill_names.py`, tested in `tests/test_skill_names.py`; the rest is unchanged.

---

## 3. Tests

| Case | Result |
| --- | --- |
| A fence in a list item holds a link | No link finding |
| A fenced `tj` command inside `<example>` or `<details>` | No harness finding |
| Prose after such a block names TJentic | A harness finding on its line |
| A fence whose closer is indented four spaces or quoted | A close-the-fence finding, and the text is still checked |
| A four-backtick fence closed by three backticks | A close-the-fence finding, and the text is still checked |
