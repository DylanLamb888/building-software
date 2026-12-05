#!/usr/bin/env python3
"""PreToolUse hook for the building-software plugin.

Claude Code runs this before every Bash, Edit and Write call. Inside a
building-software project (a folder with build.config.json) it refuses:

  1. code edits while a gate before 'build' is open and not waived
  2. a commit of code while the unit's checks fail
  3. recording a waiver (only the owner does that, in their own terminal)
  4. a production value in a local environment file or a shell command
  5. edits to the check scripts, receipts and the owner's approvals in .build/
  6. loosening the check settings in build.config.json after the owner approved
     them (a changed or switched-off command, a removed production marker, a new
     scan or scope exception), and code changes while they are loosened

Outside such a project it does nothing. It uses the plugin's own copy of the
check scripts, not the project's, so editing .build/ does not change its verdict.
Exit code 2 blocks the call and shows the message to Claude; 0 lets it through.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN / "scripts"))
import _lib as lib  # noqa: E402

ENV_TEMPLATES = (".env.example", ".env.sample", ".env.template")
NO_WORKAROUND = "\nDo not work around this block another way. Tell the owner what was blocked and why."


def deny(message):
    sys.stderr.write("building-software: " + message + NO_WORKAROUND + "\n")
    sys.exit(2)


def is_doc(rel):
    """Files that may change at any stage: documents, config, and Claude or pipeline settings."""
    return (
        rel.endswith(".md")
        or rel in (lib.CONFIG, lib.APPROVALS, ".gitignore")
        or rel.startswith((".claude/", ".github/", ".build/receipts/"))
    )


def is_env(rel):
    base = Path(rel).name
    return (base == ".env" or base.startswith(".env.")) and base not in ENV_TEMPLATES


def open_gates_before_build(root, cfg):
    gates = lib.gates_for(cfg)
    return [
        g for g in gates[: gates.index("build")]
        if lib.gate_problems(root, cfg, g) and not lib.waiver(cfg, g)
    ]


def settings_message(changes):
    return (
        "the check settings in build.config.json are locked since the owner approved them, and this loosens them:\n"
        + "\n".join(f"  - {c}" for c in changes)
        + "\nShow the owner the exact change and why. If they agree, they run this in their own terminal, "
        "with their reason: " + lib.SETTINGS_COMMAND
    )


def new_config_text(tool, inp, path):
    """The text build.config.json would hold after this edit, or None when it cannot be worked out."""
    if tool == "Write":
        return inp.get("content") or ""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    edits = inp.get("edits") or [inp]
    for e in edits:
        old, new = e.get("old_string") or "", e.get("new_string") or ""
        if not old or old not in text:
            return None
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def waive_command(gate):
    return f'python3 .build/status.py --waive {gate} --reason "your reason"'


# ---------- Edit / Write ----------

def guard_edit(tool, inp, cwd):
    raw = inp.get("file_path") or inp.get("notebook_path") or ""
    if not raw:
        return
    path = Path(raw) if os.path.isabs(raw) else Path(cwd) / raw
    path = Path(os.path.abspath(path))
    root = lib.find_root(path.parent if path.parent.exists() else cwd)
    if root is None:
        return
    try:
        rel = str(path.relative_to(root.resolve()))
    except ValueError:
        try:
            rel = str(path.resolve().relative_to(root.resolve()))
        except ValueError:
            return
    cfg = lib.load_config(root)
    new_text = (inp.get("content") or "") + (inp.get("new_string") or "") + (inp.get("new_source") or "")

    if rel.startswith(".build/"):
        deny(
            f"{rel} is not edited by hand. The check scripts come from the plugin "
            "(refresh them with scaffold.py --update) and receipts are written by verify.py."
        )

    if rel == lib.CONFIG:
        changed = False
        if tool == "Write":
            try:
                changed = json.loads(inp.get("content") or "{}").get("waivers", []) != cfg.get("waivers", [])
            except (json.JSONDecodeError, AttributeError):
                changed = False
        else:
            changed = '"gate"' in new_text or '"waivers"' in new_text
        if changed:
            deny(
                "only the owner records a waiver. Ask them to run this in their own terminal, "
                "with their reason: " + waive_command("GATE")
            )
        locked = lib.load_approvals(root)["settings"]
        if locked:
            after = new_config_text(tool, inp, path)
            try:
                loosens = lib.weakened(locked, lib.protected(json.loads(after))) if after is not None else []
            except (json.JSONDecodeError, AttributeError, TypeError, KeyError):
                loosens = ["the file would no longer be valid JSON with the expected fields"]
            if loosens:
                deny(settings_message(loosens))

    if is_env(rel):
        hit = [m for m in lib.locked_markers(root, cfg) if m in new_text]
        if hit:
            deny(
                f"{rel} would hold a production value ({hit[0]}). A build session works with development "
                "credentials only; production values are entered by the owner in the platform's own dashboard."
            )

    if not is_doc(rel):
        loosened = lib.settings_problems(root, cfg)
        if loosened:
            deny(f"cannot change {rel}: " + settings_message(loosened) + "\nOr change the settings back.")
        blocking = open_gates_before_build(root, cfg)
        if blocking:
            deny(
                f"cannot change {rel}: the gate(s) before 'build' are still open: {', '.join(blocking)}. "
                "Run `python3 .build/status.py` and finish that stage first. If the owner wants to skip it, "
                "they record the waiver themselves in their own terminal: " + waive_command(blocking[0])
            )


# ---------- Bash ----------

def changed_files(root, staged_only):
    cmd = ["git", "diff", "--cached", "--name-only"] if staged_only else \
          ["git", "status", "--porcelain", "--untracked-files=all"]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    if r.returncode != 0:
        return []
    if staged_only:
        return [f for f in r.stdout.splitlines() if f.strip()]
    out = []
    for line in r.stdout.splitlines():
        p = line[3:]
        if " -> " in p:
            p = p.split(" -> ", 1)[1]
        out.append(p.strip().strip('"'))
    return out


def guard_bash(command, cwd):
    m = re.match(r"\s*cd\s+([^\s;&|]+)", command)
    start = cwd
    if m:
        target = os.path.expanduser(m.group(1).strip("'\""))
        start = target if os.path.isabs(target) else os.path.join(cwd, target)
    root = lib.find_root(start) if os.path.isdir(start) else lib.find_root(cwd)
    if root is None:
        return
    cfg = lib.load_config(root)

    if re.search(r"status\.py\b[^|;&\n]*--waive", command):
        deny(
            "only the owner records a waiver. Ask them for their reason, then ask them to run the "
            "command themselves in their own terminal. Do not run it for them."
        )

    if re.search(r"status\.py\b[^|;&\n]*--approve", command):
        deny(
            "only the owner approves a change to the check settings. Show them the change and why, then ask "
            "them to run the command themselves in their own terminal. Do not run it for them."
        )

    if re.search(r"(?:>>?|\btee\b|\bsed\s+-i|\brm\b|\bmv\b)[^|;&\n]*\.build/(?!receipts)", command) \
            and "scaffold.py" not in command:
        deny("the check scripts in .build/ are not changed from a shell command.")

    if "hooks/approve.py" in command or (
        "approvals.json" in command
        and not re.fullmatch(r"\s*(?:cat|ls|git\s+(?:add|status|diff|log|show))\b[^|;&><\n]*", command)
    ):
        deny(
            "the owner's approvals are recorded only from the owner's own message or their own terminal. "
            "A document is approved when the owner replies with its APPROVE line."
        )

    hit = [mk for mk in lib.locked_markers(root, cfg) if mk in command]
    if hit:
        deny(
            f"this command contains a production value ({hit[0]}). A build session works with "
            "development credentials only. Production is changed through the release pipeline."
        )

    if re.search(r"\bgit\b[^|;&\n]*\bcommit\b", command):
        adds = bool(re.search(r"\bgit\b[^|;&\n]*\badd\b", command)) or bool(
            re.search(r"\bcommit\b[^|;&\n]*\s(-[a-zA-Z]*a[a-zA-Z]*|--all)\b", command)
        )
        files = changed_files(root, staged_only=not adds)
        code = [f for f in files if not is_doc(f)]
        if not code:
            return  # documents only: nothing for the checks to say
        loosened = lib.settings_problems(root, cfg)
        if loosened:
            deny("cannot commit code: " + settings_message(loosened) + "\nOr change the settings back.")
        blocking = open_gates_before_build(root, cfg)
        if blocking:
            deny(
                f"cannot commit code while the gate(s) before 'build' are open: {', '.join(blocking)}."
            )
        r = subprocess.run(
            [sys.executable, str(PLUGIN / "scripts" / "verify.py")], cwd=root, capture_output=True, text=True
        )
        if r.returncode != 0:
            deny(
                "commit refused: the unit's checks do not pass.\n\n" + r.stdout[-2500:] +
                "\nFix the cause and commit again. Never weaken, skip or delete a test to get a pass. "
                "Unfinished work is not committed to any branch; it stays in the working folder."
            )


def main():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return
    tool = event.get("tool_name") or ""
    inp = event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    if tool == "Bash":
        guard_bash(inp.get("command") or "", cwd)
    elif tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        guard_edit(tool, inp, cwd)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # a broken hook must not block all work; say so and let the call through
        sys.stderr.write(f"building-software guard error (call allowed): {e}\n")
        sys.exit(0)
