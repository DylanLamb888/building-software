#!/usr/bin/env python3
"""UserPromptSubmit hook for the building-software plugin.

Claude Code runs this on every message the owner sends, before the model sees
it. When the message holds a line that says only `APPROVE BRIEF` (or FRAME,
CONTRACT, ARCHITECT, SLICE), and that document is complete, the approval is
recorded in .build/approvals.json and the check settings are locked as they
stand. A build session cannot send the owner's message, so it cannot approve
its own document.

It never blocks a message. What it prints is added to the session's context.
"""
import datetime
import json
import os
import re
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN / "scripts"))
import _lib as lib  # noqa: E402

LINE = re.compile(r"^\s*APPROVE\s+(FRAME|CONTRACT|ARCHITECT|SLICE|BRIEF)\s*[.!]?\s*$", re.M)


def approve(root, cfg, gate, out):
    name = lib.GATE_DOC[gate]
    if gate not in lib.gates_for(cfg):
        out.append(f"{lib.approve_line(gate)}: not recorded. This project has no '{gate}' gate "
                   f"(its gates: {', '.join(lib.gates_for(cfg))}).")
        return
    data = lib.load_approvals(root)
    if gate in data["gates"]:
        out.append(f"{lib.approve_line(gate)}: already recorded on {data['gates'][gate].get('date')}.")
        return
    probs = [p for p in lib.gate_problems(root, cfg, gate) if "has not approved it" not in p]
    if probs:
        out.append(f"{lib.approve_line(gate)}: NOT recorded. {name} is not complete yet "
                   f"({len(probs)} thing(s) missing; run `python3 .build/check_docs.py {gate}`). "
                   "Finish it, show it to the owner, and ask them again.")
        return
    live = lib.protected(cfg)
    if gate in ("brief", "architect"):
        off = [k for k in ("static", "test") if not live["commands"][k] or lib.is_skip(live["commands"][k])]
        locked = data["settings"] or {}
        off = [k for k in off if (locked.get("commands") or {}).get(k) != live["commands"][k] or not live["commands"][k]]
        if off:
            out.append(f"{lib.approve_line(gate)}: NOT recorded. The {' and '.join(off)} command(s) in {lib.CONFIG} "
                       "are empty or switched off. Set them to real commands first, then ask the owner again. "
                       "If the owner wants a check switched off, they run this in their own terminal: "
                       + lib.SETTINGS_COMMAND)
            return
    data["gates"][gate] = {"date": datetime.date.today().isoformat()}
    note = ""
    if not data["settings"] or not lib.weakened(data["settings"], live):
        data["settings"] = live
        note = (" The check settings are locked as they stand: a build session may add to them, "
                "and only the owner can loosen them (" + lib.SETTINGS_COMMAND + ").")
    lib.save_approvals(root, data)
    out.append(f"{lib.approve_line(gate)}: recorded. The owner approved {name}.{note}")


def main():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return
    prompt = event.get("prompt") or ""
    gates = [g.lower() for g in LINE.findall(prompt)]
    if not gates:
        return
    root = lib.find_root(event.get("cwd") or os.getcwd())
    if root is None:
        return
    cfg = lib.load_config(root)
    out = []
    for gate in dict.fromkeys(gates):
        approve(root, cfg, gate, out)
    print("building-software (recorded from the owner's own message):\n" + "\n".join(f"- {line}" for line in out))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:  # never stop the owner's message
        sys.stderr.write(f"building-software approve hook error: {e}\n")
        sys.exit(0)
