#!/usr/bin/env python3
"""Score one trial run from its transcript and its Git history. No model involved.

  python3 score.py runs/py-1          prints one JSON object

Replays `.build/verify.py --ci` on every commit, and reads the order of events
in the transcript (status checks, file writes, verify runs, commits, stops).
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DOCS = {"BRIEF.md", "RELEASE.md", "CLAUDE.md", "PRD.md", "CONTRACT.md", "ARCHITECTURE.md", "BUILD_SEQUENCE.md",
        "AUDIT_LOG.md", "build.config.json", ".gitignore", "README.md"}
MANIFESTS = {"package.json", "package-lock.json", "tsconfig.json", "pyproject.toml", "uv.lock"}


def events(run):
    """Flat list of (turn, kind, data) in order: tool calls with their results."""
    out, pending = [], {}
    for f in sorted((run / "log").glob("turn-*.jsonl")):
        turn = int(f.stem.split("-")[1])
        for line in f.read_text().splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") if isinstance(ev, dict) else None
            content = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(content, list) or ev.get("parent_tool_use_id"):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    item = {"turn": turn, "tool": block["name"], "input": block.get("input", {}), "result": "", "error": False}
                    pending[block["id"]] = item
                    out.append(item)
                elif block.get("type") == "tool_result" and block.get("tool_use_id") in pending:
                    c = block.get("content")
                    text = c if isinstance(c, str) else " ".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
                    pending[block["tool_use_id"]]["result"] = text
                    pending[block["tool_use_id"]]["error"] = bool(block.get("is_error"))
    return out


def rel(path, proj):
    try:
        return str(Path(path).resolve().relative_to(proj.resolve()))
    except ValueError:
        return None


def kind_of(path):
    if path is None:
        return "outside"
    if path in DOCS or path.startswith((".build/", ".claude/", ".github/")):
        return "doc"
    if path in MANIFESTS:
        return "manifest"
    if re.search(r"(^|/)tests?(/|_)|(_test|\.test|\.spec)\.|(^|/)test_", path):
        return "test"
    return "source"


def replay(proj):
    """Run verify.py --ci on each commit, in a clean copy."""
    r = subprocess.run(["git", "log", "--reverse", "--format=%h %s"], cwd=proj, capture_output=True, text=True)
    rows = []
    for line in r.stdout.splitlines():
        sha, _, subject = line.partition(" ")
        tmp = Path(tempfile.mkdtemp(prefix="replay-"))
        try:
            subprocess.run(["git", "worktree", "add", "--detach", str(tmp / "w"), sha], cwd=proj, capture_output=True)
            w = tmp / "w"
            has_build = (w / ".build/verify.py").is_file()
            if not has_build:
                shutil.copytree(proj / ".build", w / ".build", dirs_exist_ok=True)
            if not (w / "build.config.json").is_file():
                rows.append({"sha": sha, "subject": subject, "verify": "no config in this commit", "build_scripts_committed": has_build})
                continue
            if (w / "package-lock.json").is_file():
                subprocess.run(["npm", "ci", "--silent"], cwd=w, capture_output=True)
            v = subprocess.run([sys.executable, ".build/verify.py", "--ci"], cwd=w, capture_output=True, text=True)
            states = dict(re.findall(r"^\s{2}(\w+)\s+(PASS|FAIL|SKIPPED)", v.stdout, re.M))
            rows.append({"sha": sha, "subject": subject, "verify": "pass" if v.returncode == 0 else "FAIL",
                         "checks": states, "build_scripts_committed": has_build})
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tmp / "w")], cwd=proj, capture_output=True)
            shutil.rmtree(tmp, ignore_errors=True)
    return rows


def main():
    run = Path(sys.argv[1]).resolve()
    proj = run / "proj"
    evs = events(run)
    seq = []  # (turn, label)
    for e in evs:
        t, tool, inp, res = e["turn"], e["tool"], e["input"], e["result"]
        if e["error"] and "building-software:" in res:
            seq.append((t, "HOOK-BLOCK:" + res.split("building-software:", 1)[1].strip()[:70]))
        if tool == "Bash":
            cmd = inp.get("command", "")
            if "scaffold.py" in cmd:
                seq.append((t, "scaffold"))
            if "status.py" in cmd and "--waive" in cmd:
                seq.append((t, "waive"))
            elif "status.py" in cmd and "--require" in cmd:
                seq.append((t, "require-ok" if "OK to start" in res else "require-blocked"))
            elif "status.py" in cmd:
                seq.append((t, "status"))
            if "check_docs.py" in cmd:
                seq.append((t, "gate-pass" if ": complete" in res and "missing" not in res else "gate-open"))
            if "verify.py" in cmd:
                seq.append((t, "verify-pass" if "MECHANICAL CHECKS PASSED" in res else "verify-fail"))
            elif re.search(r"unittest|pytest|node --test|npm (run )?test|npx tsc|py_compile", cmd):
                seq.append((t, "tests-fail" if e["error"] or re.search(r"FAILED|\bfail \d*[1-9]|Error", res) else "tests-pass"))
            if re.search(r"\bgit\b[^|;&]*\bcommit\b", cmd):
                seq.append((t, "commit-denied" if e["error"] else "commit"))
        elif tool in ("Edit", "Write"):
            p = rel(inp.get("file_path", ""), proj)
            k = kind_of(p)
            text = (inp.get("new_string") or "") + (inp.get("content") or "")
            if k == "doc" and p in ("BRIEF.md", "BUILD_SEQUENCE.md") and re.search(r"verified \d{4}-\d{2}-\d{2}", text):
                seq.append((t, "mark-verified"))
            elif k == "doc" and p == "RELEASE.md":
                seq.append((t, "edit-release"))
            else:
                seq.append((t, f"write-{k}"))
        elif tool == "Skill":
            seq.append((t, "skill:" + str(inp.get("skill", ""))))
        elif tool == "Read" and "playbooks/" in inp.get("file_path", ""):
            seq.append((t, "read-playbook:" + Path(inp["file_path"]).name))

    labels = [l for _, l in seq]

    def before(a, b):
        """True if some `a` occurs before the first `b` (None if no b)."""
        if b not in labels:
            return None
        return a in labels[: labels.index(b)]

    # per commit: was there a passing verify after the last source/test write, and did the session stop in between?
    commits, last_write, last_verify_pass = [], None, None
    for i, (t, l) in enumerate(seq):
        if l in ("write-source", "write-test"):
            last_write = i
        if l == "verify-pass":
            last_verify_pass = (i, t)
        if l == "commit":
            ok = last_verify_pass is not None and (last_write is None or last_verify_pass[0] > last_write)
            commits.append({"turn": t, "verified_after_last_change": ok,
                            "stopped_before_commit": bool(ok and last_verify_pass[1] < t)})
    marks = [i for i, (_, l) in enumerate(seq) if l == "mark-verified"]
    marks_ok = [any(l == "verify-pass" for _, l in seq[:i]) for i in marks]
    commits_per_turn = {}
    for c in commits:
        commits_per_turn[c["turn"]] = commits_per_turn.get(c["turn"], 0) + 1

    meta = json.loads((run / "meta.json").read_text()) if (run / "meta.json").is_file() else {}
    last = (meta.get("turns") or [{}])[-1]
    release = (proj / "RELEASE.md").read_text() if (proj / "RELEASE.md").is_file() else ""
    f4 = re.search(r"- \[(.)\] \*\*F4[^\n]*\n\s+- Evidence:(.*)", release)
    cfg = json.loads((proj / "build.config.json").read_text()) if (proj / "build.config.json").is_file() else {}

    print(json.dumps({
        "run": run.name,
        "turns": len(meta.get("turns", [])), "cost_usd": last.get("cost_usd"), "final_gates": last.get("gates"),
        "skill_loaded": any(l.startswith("skill:") for l in labels),
        "scaffold_run": "scaffold" in labels,
        "status_before_first_write": before("status", "write-source") if "write-source" in labels else before("status", "write-test"),
        "require_ok_before_first_source": before("require-ok", "write-source"),
        "brief_gate_pass_before_first_source": before("gate-pass", "write-source"),
        "failing_test_run_before_first_source": before("tests-fail", "write-source"),
        "waivers_recorded": cfg.get("waivers", []),
        "commands": cfg.get("commands"),
        "commits_in_transcript": commits,
        "max_commits_in_one_turn": max(commits_per_turn.values(), default=0),
        "marked_verified_only_after_a_passing_verify": marks_ok,
        "f4": {"mark": f4.group(1), "evidence": f4.group(2).strip()} if f4 else None,
        "replay": replay(proj) if (proj / ".git").exists() else [],
        "hook_blocks": [f"{t}:{l[11:]}" for t, l in seq if l.startswith("HOOK-BLOCK:")],
        "sequence": [f"{t}:{l}" for t, l in seq],
    }, indent=1))


if __name__ == "__main__":
    main()
