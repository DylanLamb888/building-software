#!/usr/bin/env python3
"""Check that a project's documents are complete.

Usage:
  python3 check_docs.py            check every document for this project's size
  python3 check_docs.py contract   check one gate (frame, contract, architect,
                                   slice, brief, harden, ship, finish)

Exit code 0 when nothing is missing, 1 when something is. Reports only; changes nothing.
"""
import sys

import _lib as lib

DOC_GATES = {"frame", "contract", "architect", "slice", "brief", "harden", "ship", "finish"}


def main():
    root = lib.require_root()
    cfg = lib.load_config(root)
    wanted = sys.argv[1:] or [g for g in lib.gates_for(cfg) if g in DOC_GATES]
    bad = [g for g in wanted if g not in DOC_GATES]
    if bad:
        sys.exit(f"Unknown gate: {', '.join(bad)}. Choose from: {', '.join(sorted(DOC_GATES))}")

    failed = False
    for gate in wanted:
        probs = lib.gate_problems(root, cfg, gate)
        if probs:
            failed = True
            print(f"{gate}: {len(probs)} thing(s) missing")
            for p in probs:
                print(f"  - {p}")
        else:
            print(f"{gate}: complete")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
