# Skill sources (edit these, not the generated copies)

Each skill is written once here and rendered by `tools/build_skills.py` into three
targets:

| Target | Where | Engine command |
|---|---|---|
| In-repo Claude Code skills | `.claude/skills/<name>/SKILL.md` | `python3 "${CLAUDE_PROJECT_DIR}/paper_checker.py"` |
| Claude Code plugin | `skills/<name>/SKILL.md` | `python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py"` |
| claude.ai upload | `dist/paper-checker.zip` (one skill, steps in `steps/`) | `python3 <SKILL_DIR>/paper_checker.py` |

After editing, run:

```bash
python3 tools/build_skills.py
```

`tests/test_skills.py` fails if the generated files are out of date.

## Placeholders

| Placeholder | Meaning |
|---|---|
| `{{PC}}` | Command that runs the engine, e.g. `python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py"` |
| `{{ROOT}}` | Folder holding `schema/`, `examples/`, `DATA.md`, `LEARN.md`, `DECISIONS.md` |
| `{{RESULTS}}` | Parent folder for outputs (`results` in Claude Code, `<OUT>` on claude.ai) |
| `{{INPUT}}` | Where the inputs come from (`$ARGUMENTS` in Claude Code, the user's message on claude.ai) |
| `{{PAPER_LOC}}` | Where the paper is (`papers/` folder, or uploaded to the chat) |
| `{{DATA_LOC}}` | Where price CSVs are (`data/` folder, or uploaded to the chat) |
| `{{LOCATE}}` | Plugin only: how to find the engine if `${CLAUDE_PLUGIN_ROOT}` was not substituted |
| `{{FETCH_NETWORK}}` | Note about the Claude app's network allowlist for the optional Yahoo download |
| `{{SKILL_PREFIX}}` | `paper-checker:` for the plugin (its skills are namespaced), empty elsewhere |

Frontmatter is kept for Claude Code targets and removed for claude.ai step files.
`claude-ai-SKILL.md` is the claude.ai entry point; `test-paper.md` is Claude Code only.
