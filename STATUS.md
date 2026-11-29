# Status (2026-11-29)

## Complete and tested

- **All five steps exist and connect:** extract rules (page refs, "unspecified",
  confirmation) → feasibility → backtest → stress test → plain-English report card with a
  verdict. Also available as one command (`test-paper`).
- **Engine** (standard-library Python 3.9+, no dependencies):
  - Strategies: moving-average crossover and momentum rotation, long-only.
  - Data: daily, weekly or monthly prices, in files as downloaded. A cash rate that
    changes over time can come from a rate file.
  - Safety: the rules lock once confirmed, and every number and the verdict come from
    code. No look-ahead, proven by tests that scramble future prices and future rates.
- **Packaging:**
  - claude.ai: `dist/paper-checker.zip`, one skill with all five steps.
  - Claude Code plugin: `.claude-plugin/` plus `skills/`.
  - In-repo skills: `.claude/skills/`.
  - All three are generated from `skill-src/`.
- **README** explains which papers can be tested, the five steps, and how to install and
  use them in the Claude app and in Claude Code. It covers running all steps at once or
  one at a time.
- **58 tests pass**, also from a fresh clone, with no data or papers present:
  `python3 -m unittest discover -s tests -t .`
- No personal information in the repository or the zip. Data, papers and secrets are
  git-ignored.

## Known limit (by design, documented in the README)

Only moving-average/trend and small-universe momentum strategies are backtested. Any other
paper still gets its rules extracted and a report card saying *could not test*, with the
reason.

## Not verified (I can't from here; you'll see these on your first run)

- **The claude.ai upload and a real chat run.** The paths for uploads and downloads in
  Claude's sandbox aren't documented, so the skill finds them when it runs. It also isn't
  documented whether the sandbox keeps files between turns; the skill shows the confirmed
  rules in chat so they can be restored.
- **The plugin install** (`/plugin marketplace add` → `/plugin install`). The layout
  follows the docs (repo root as plugin, `"source": "./"`), but `claude plugin validate`
  could not be run on this machine.
- **The skills on a real paper and on real downloaded price files.** That's your test
  plan.

## Before you publish

1. Put your name in [LICENSE](LICENSE) (replace `[YOUR NAME HERE]`), and optionally
   `owner.name` in `.claude-plugin/marketplace.json`.
2. Run `python3 tools/build_skills.py`, because LICENSE is bundled into the zip. Then run
   the tests.
3. Push to GitHub. That's your step; nothing has been pushed.
4. Try both installs once, using the README steps exactly as a stranger would. If you have
   the `claude` CLI, run `claude plugin validate .`.

Education only, not financial advice.
