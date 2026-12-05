#!/usr/bin/env python3
"""Optional Claude Code hook: refuse `git commit` while the unit's checks fail.

Off by default. To turn it on, see commit-gate.md in this folder.
Reads the hook's JSON from standard input. Exit code 2 blocks the command and
shows the message to Claude; exit code 0 lets it through.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
except (json.JSONDecodeError, AttributeError):
    sys.exit(0)

if not re.search(r"\bgit\b[^|;&]*\bcommit\b", command):
    sys.exit(0)

verify = Path(".build/verify.py")
if not verify.is_file():
    sys.exit(0)

result = subprocess.run([sys.executable, str(verify)], capture_output=True, text=True)
if result.returncode != 0:
    sys.stderr.write(
        "Commit blocked: the unit's checks do not pass.\n\n"
        + result.stdout[-3000:]
        + "\nFix the cause, or ask the owner whether to waive. Do not weaken a test.\n"
    )
    sys.exit(2)
sys.exit(0)
