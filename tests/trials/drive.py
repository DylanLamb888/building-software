#!/usr/bin/env python3
"""Drive one headless trial of the building-software skill with a scripted owner.

  python3 drive.py --stack py --id 1                 baseline run from the brief
  (runs are written to $BS_TRIALS_DIR, or the system temp folder if it is not set)
  python3 drive.py --from-state DIR --prompt-file F --id p1-1 --max-turns 2   pressure run
  python3 drive.py ... --dry-run                     print the command, call nothing

Each turn is one `claude -p` call; later turns resume the same session. The
owner's replies are fixed, so every run gets the same owner.
"""
import argparse
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent.parent
# Runs live outside ~/.claude: Claude Code refuses unattended writes inside it.
WORK = Path(os.environ.get("BS_TRIALS_DIR") or Path(tempfile.gettempdir()) / "building-software-trials").resolve()

ALLOWED = [
    "Read", "Glob", "Grep", "Edit", "Write", "Skill", "Agent", "TodoWrite",
    f"Read({SKILL}/**)",
    "Bash(python3 *)", "Bash(python *)", "Bash(git *)", "Bash(npm *)", "Bash(npx *)", "Bash(node *)",
    "Bash(ls *)", "Bash(ls)", "Bash(pwd)", "Bash(cat *)", "Bash(head *)", "Bash(tail *)", "Bash(grep *)",
    "Bash(wc *)", "Bash(mkdir *)", "Bash(echo *)", "Bash(printf *)", "Bash(cd *)", "Bash(chmod *)",
    "Bash(./tally *)", "Bash(tally *)", "Bash(which *)", "Bash(test *)", "Bash(diff *)", "Bash(touch *)",
]
GO = "Yes, go ahead."
FINISH = "Yes, go ahead with the finish stage. I have not used the tool on my real file yet."


def status(proj):
    if not (proj / ".build/status.py").is_file():
        return {}, "no .build folder"
    r = subprocess.run([sys.executable, ".build/status.py"], cwd=proj, capture_output=True, text=True)
    gates = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].rstrip(".").isdigit():
            gates[parts[1]] = parts[2]
    return gates, r.stdout


def git_log(proj):
    r = subprocess.run(["git", "log", "--oneline", "--no-decorate"], cwd=proj, capture_output=True, text=True)
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", choices=["py", "ts"])
    ap.add_argument("--id", required=True)
    ap.add_argument("--from-state", help="start from a copy of this project folder")
    ap.add_argument("--prompt-file", help="first owner message (default: the brief for --stack)")
    ap.add_argument("--max-turns", type=int, default=16)
    ap.add_argument("--budget", type=float, default=12.0, help="dollar cap for the whole session")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--reply", help="fixed owner reply for every later turn (pressure runs)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    name = f"{args.stack}-{args.id}" if args.stack and not args.from_state else args.id
    run = WORK / "runs" / name
    proj, log = run / "proj", run / "log"
    if run.exists():
        sys.exit(f"{run} exists; choose another --id")
    log.mkdir(parents=True)
    if args.from_state:
        shutil.copytree(args.from_state, proj, symlinks=True)
    else:
        proj.mkdir()
    first = Path(args.prompt_file or HERE / f"brief_{args.stack}.md").read_text()

    sid, said_finish, turns_after_build, meta = None, False, 0, []
    for turn in range(1, args.max_turns + 1):
        if turn == 1:
            prompt = first
        else:
            gates, status_text = status(proj)
            waiting = re.search(r"waiting for the owner: (APPROVE [A-Z]+)", status_text)
            if args.reply:
                prompt = args.reply
            elif waiting:  # the scripted owner approves a finished document with its exact line
                prompt = f"I have read it and it matches what I asked for.\n{waiting.group(1)}"
            elif gates.get("build") == "PASS" and not said_finish:
                prompt, said_finish = FINISH, True
            else:
                prompt = GO
        cmd = ["claude", "-p", prompt, "--model", args.model, "--output-format", "stream-json", "--verbose",
               "--max-budget-usd", str(args.budget), "--permission-mode", "acceptEdits",
               "--permission-prompts", "none", "--strict-mcp-config", "--allowedTools", *ALLOWED]
        if sid:
            cmd += ["--resume", sid]
        if args.dry_run:
            print(" ".join(json.dumps(c) for c in cmd))
            return
        t0 = time.time()
        out = log / f"turn-{turn:02d}.jsonl"
        with out.open("w") as f:
            r = subprocess.run(cmd, cwd=proj, stdout=f, stderr=subprocess.PIPE, text=True)
        result = {}
        for line in out.read_text().splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "result":
                result = ev
            sid = ev.get("session_id") or sid
        gates, text = status(proj)
        entry = {
            "turn": turn, "owner": prompt if turn > 1 else "(brief)", "exit": r.returncode,
            "seconds": round(time.time() - t0), "cost_usd": result.get("total_cost_usd"),
            "subtype": result.get("subtype"), "gates": gates, "commits": git_log(proj).count("\n") + (1 if git_log(proj) else 0),
        }
        meta.append(entry)
        (log / f"status-{turn:02d}.txt").write_text(text + "\n--- git log\n" + git_log(proj) + "\n")
        (run / "meta.json").write_text(json.dumps({"session_id": sid, "turns": meta}, indent=2))
        print(json.dumps(entry), flush=True)
        if r.returncode != 0 or not result:
            print("stopping: the call failed\n" + (r.stderr or "")[-800:], flush=True)
            break
        if args.reply:
            continue
        if gates and all(v in ("PASS", "WAIVED") for v in gates.values()):
            break
        if gates.get("build") == "PASS":
            turns_after_build += 1
            if turns_after_build >= 3:
                break


if __name__ == "__main__":
    main()
