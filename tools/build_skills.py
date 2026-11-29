"""Render skill-src/ into the three targets. Standard library only.

    python3 tools/build_skills.py          # write all targets
    python3 tools/build_skills.py --check  # exit 1 if any target is out of date

Targets:
  .claude/skills/<name>/SKILL.md   Claude Code, when this repository is the open project
  skills/<name>/SKILL.md           Claude Code plugin (.claude-plugin/plugin.json)
  dist/paper-checker.zip           claude.ai upload: one skill, steps in steps/
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
import zipfile
from typing import Dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill-src")

SKILLS = ["extract-strategy", "check-feasibility", "run-backtest", "stress-test",
          "report-card", "test-paper"]
CLAUDE_AI_STEPS = SKILLS[:-1]          # test-paper's job is done by the claude.ai SKILL.md
CLAUDE_AI_NAME = "paper-checker"
ZIP_PATH = os.path.join(ROOT, "dist", CLAUDE_AI_NAME + ".zip")

# Files bundled into the claude.ai skill, besides SKILL.md and steps/.
BUNDLE = ["paper_checker.py", "STRATEGIES.md", "DATA.md", "LEARN.md", "DECISIONS.md", "LICENSE",
          "schema/strategy.json", "examples/demo-ma-crossover/strategy.json",
          "examples/demo-momentum/strategy.json"]

VALUES: Dict[str, Dict[str, str]] = {
    "repo": {
        "PC": 'python3 "${CLAUDE_PROJECT_DIR}/paper_checker.py"',
        "ROOT": "${CLAUDE_PROJECT_DIR}",
        "RESULTS": "results",
        "INPUT": "`$ARGUMENTS`",
        "PAPER_LOC": "usually in `papers/`",
        "DATA_LOC": "usually in `data/`",
        "SKILL_PREFIX": "",
        "LOCATE": "",
        "FETCH_NETWORK": "",
    },
    "plugin": {
        "PC": 'python3 "${CLAUDE_PLUGIN_ROOT}/paper_checker.py"',
        "ROOT": "${CLAUDE_PLUGIN_ROOT}",
        "RESULTS": "results",
        "INPUT": "`$ARGUMENTS`",
        "PAPER_LOC": "a PDF or text file the user points to",
        "DATA_LOC": "CSV files the user points to",
        "SKILL_PREFIX": "paper-checker:",
        "LOCATE": "If a command below still shows `${CLAUDE_PLUGIN_ROOT}` literally instead of a folder path, find the plugin folder with `find / -name paper_checker.py -path \"*paper*\" 2>/dev/null | head -1` and use that file's folder in its place.\n",
        "FETCH_NETWORK": " (in the Claude app the sandbox may only reach package sites; the "
                         "user can allow *.yahoo.com under Settings > Capabilities > Domain allowlist)",
    },
    "claude_ai": {
        "PC": "python3 <SKILL_DIR>/paper_checker.py",
        "ROOT": "<SKILL_DIR>",
        "RESULTS": "<OUT>",
        "INPUT": "the user's message and uploaded files",
        "PAPER_LOC": "uploaded by the user",
        "DATA_LOC": "uploaded by the user",
        "SKILL_PREFIX": "",
        "LOCATE": "",
        "FETCH_NETWORK": " (the Claude app's sandbox may only reach package sites; the user "
                         "can allow *.yahoo.com under Settings > Capabilities > Domain allowlist)",
    },
}

GENERATED_NOTE = ("<!-- Generated from skill-src/{name}.md by tools/build_skills.py. "
                  "Edit the source, then rebuild. -->\n")


def render(text: str, values: Dict[str, str]) -> str:
    for key, val in values.items():
        text = text.replace("{{" + key + "}}", val)
    left = re.findall(r"\{\{[A-Z_]+\}\}", text)
    if left:
        raise SystemExit(f"unknown placeholder(s): {sorted(set(left))}")
    return text


def split_frontmatter(text: str):
    if not text.startswith("---\n"):
        raise SystemExit("source must start with frontmatter")
    end = text.index("\n---\n", 4)
    return text[:end + 5], text[end + 5:]


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def claude_code_files(target: str) -> Dict[str, str]:
    base = ".claude/skills" if target == "repo" else "skills"
    out = {}
    for name in SKILLS:
        front, body = split_frontmatter(render(read(os.path.join(SRC, name + ".md")), VALUES[target]))
        out[f"{base}/{name}/SKILL.md"] = front + GENERATED_NOTE.format(name=name) + body
    return out


def claude_ai_zip() -> bytes:
    files = {"SKILL.md": read(os.path.join(SRC, "claude-ai-SKILL.md"))}
    for name in CLAUDE_AI_STEPS:
        _, body = split_frontmatter(render(read(os.path.join(SRC, name + ".md")), VALUES["claude_ai"]))
        files[f"steps/{name}.md"] = body.lstrip("\n")
    engine_dir = os.path.join(ROOT, "engine")
    for fn in sorted(os.listdir(engine_dir)):
        if fn.endswith(".py"):
            files[f"engine/{fn}"] = read(os.path.join(engine_dir, fn))
    for rel in BUNDLE:
        files[rel] = read(os.path.join(ROOT, rel))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            info = zipfile.ZipInfo(f"{CLAUDE_AI_NAME}/{rel}", date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, files[rel].encode("utf-8"))
    return buf.getvalue()


def all_outputs() -> Dict[str, bytes]:
    out = {}
    for target in ("repo", "plugin"):
        out.update({k: v.encode("utf-8") for k, v in claude_code_files(target).items()})
    out[os.path.relpath(ZIP_PATH, ROOT)] = claude_ai_zip()
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="only report out-of-date files")
    a = p.parse_args(argv)
    stale = []
    for rel, data in all_outputs().items():
        path = os.path.join(ROOT, rel)
        current = None
        if os.path.exists(path):
            with open(path, "rb") as f:
                current = f.read()
        if current == data:
            continue
        stale.append(rel)
        if not a.check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
    if a.check:
        if stale:
            print("out of date (run python3 tools/build_skills.py):\n  " + "\n  ".join(stale))
            return 1
        print("all generated skill files are up to date")
        return 0
    print(f"wrote {len(stale)} file(s)" + (":\n  " + "\n  ".join(stale) if stale else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
