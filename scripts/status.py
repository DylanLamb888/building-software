#!/usr/bin/env python3
"""Report which stage a project is in, which gate is open, and the next step.

Usage:
  python3 status.py                          show every gate and the next step
  python3 status.py --require build          exit 1 if any gate before 'build' is open
  python3 status.py --waive contract --reason "why"   record a waiver for a gate
  python3 status.py --approve-settings --reason "why" accept the check settings as they stand

Waivers and settings approvals are typed by the owner in their own terminal.
A document is approved when the owner's own message holds its APPROVE line.

A gate is PASS when its checks find nothing missing, WAIVED when the owner has
recorded a waiver, and OPEN otherwise. The current stage is the first OPEN gate.
"""
import argparse
import datetime
import sys

import _lib as lib


def evaluate(root, cfg):
    rows = []
    for gate in lib.gates_for(cfg):
        probs = lib.gate_problems(root, cfg, gate)
        if not probs:
            state = "PASS"
        elif lib.waiver(cfg, gate):
            state = "WAIVED"
        else:
            state = "OPEN"
        rows.append((gate, state, probs))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--require", metavar="GATE", help="exit 1 if a gate before GATE is open")
    ap.add_argument("--waive", metavar="GATE", help="record a waiver for GATE")
    ap.add_argument("--approve-settings", action="store_true",
                    help="accept the check settings in build.config.json as they stand (owner only)")
    ap.add_argument("--reason", help="the owner's reason, in their words")
    args = ap.parse_args()

    root = lib.require_root()
    cfg = lib.load_config(root)
    gates = lib.gates_for(cfg)

    if args.waive:
        if args.waive not in gates:
            sys.exit(f"Unknown gate '{args.waive}'. This project's gates: {', '.join(gates)}")
        if not args.reason or len(args.reason.strip()) < 10:
            sys.exit("A waiver needs --reason with the owner's actual reason (at least a short sentence).")
        cfg.setdefault("waivers", []).append(
            {"gate": args.waive, "reason": args.reason.strip(), "date": datetime.date.today().isoformat()}
        )
        lib.save_config(root, cfg)
        print(f"Waiver recorded for '{args.waive}' in {lib.CONFIG}. It stays visible in every status report.")
        return

    if args.approve_settings:
        if not args.reason or len(args.reason.strip()) < 10:
            sys.exit("Approving a settings change needs --reason with the owner's actual reason (at least a short sentence).")
        data = lib.load_approvals(root)
        live = lib.protected(cfg)
        changes = lib.weakened(data["settings"], live) if data["settings"] else []
        data["settings"] = live
        data["settings_changes"].append(
            {"date": datetime.date.today().isoformat(), "reason": args.reason.strip(), "loosened": changes}
        )
        lib.save_approvals(root, data)
        print(f"Check settings approved as they stand, in {lib.APPROVALS}." + (" Loosened:" if changes else ""))
        for c in changes:
            print(f"  - {c}")
        return

    rows = evaluate(root, cfg)
    print(f"Project: {cfg.get('name') or root.name}   Size: {cfg.get('size', 'full')}   Folder: {root}")
    print()
    for n, (gate, state, probs) in enumerate(rows, 1):
        note = ""
        if state == "OPEN":
            note = f"  ({len(probs)} thing(s) missing)"
            if len(probs) == 1 and "has not approved it" in probs[0]:
                note = f"  (waiting for the owner: {lib.approve_line(gate)})"
        elif state == "WAIVED":
            w = lib.waiver(cfg, gate)
            note = f"  (waived {w.get('date')}: {w.get('reason')}; {len(probs)} thing(s) still missing)"
        print(f"  {n}. {gate:<10} {state}{note}")
    print()

    loosened = lib.settings_problems(root, cfg)
    if loosened:
        print("Check settings loosened since the owner approved them (code changes are refused until this is settled):")
        for c in loosened:
            print(f"  - {c}")
        print(f"  Change them back, or the owner runs: {lib.SETTINGS_COMMAND}")
        print()

    current = next(((g, p) for g, s, p in rows if s == "OPEN"), None)
    if current is None:
        print("Every gate is passed or waived. See playbooks/after-launch.md.")
    else:
        gate, probs = current
        print(f"Current stage: {gate}")
        playbook = "small.md" if cfg.get("size") == "small" else lib.PLAYBOOK[gate]
        print(f"Playbook: playbooks/{playbook}")
        print("Missing:")
        for p in probs[:12]:
            print(f"  - {p}")
        if len(probs) > 12:
            print(f"  ... and {len(probs) - 12} more (run check_docs.py {gate})")

    if args.require:
        if args.require not in gates:
            sys.exit(f"Unknown gate '{args.require}'. This project's gates: {', '.join(gates)}")
        blocking = [g for g, s, _ in rows[: gates.index(args.require)] if s == "OPEN"]
        if blocking:
            print()
            print(f"BLOCKED: cannot start '{args.require}'. Open gate(s) before it: {', '.join(blocking)}.")
            print("Close them, or record the owner's waiver with --waive GATE --reason \"...\".")
            sys.exit(1)
        print()
        print(f"OK to start '{args.require}'.")


if __name__ == "__main__":
    main()
