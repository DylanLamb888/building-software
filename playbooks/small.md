# Small projects: brief, build, finish

**For:** a script, a tool, one feature in an existing project. No other people's data, no login, at most about five units.
**Produces:** `BRIEF.md`, code and tests, `RELEASE.md` items F1 to F4.
**Gates:** `python3 .build/check_docs.py brief`, then every unit `verified`, then `python3 .build/check_docs.py finish`.

The small size keeps the same habits as the full size with less paper: say what done means, build the thinnest working path first, test first, verify, and show evidence.

## Stage: brief

1. **Run** `python3 .build/status.py`.
2. **Interview and write `BRIEF.md`**, one question at a time. If `mattpocock-skills:grilling` (or `grilling`) is in this session's skill list and the owner has not already answered every section, load it for the interview:
   - **Goal:** what it is and why, in two or three sentences.
   - **Who uses it:** the person and their situation.
   - **Done criteria:** a numbered list; each line is an exact action and the exact result expected.
   - **Out of scope:** what it will not do.
   - **Stack:** the language and tools, each with the requirement that led to it. When two fit, take the more proven. Set `commands` in `build.config.json` (see `reference/config.md`).
   - **Data and secrets:** what it reads, writes and stores; every key it needs and where that key is kept. Never in a file Git tracks.
   Done when: each section is written and the guidance comments are deleted.
3. **Write the units** at the bottom of `BRIEF.md`, in the format shown there. Unit 1 is the tracer bullet: the thinnest path from real input to real output. Its rung 6 says where it runs for real, or `not deployable: reason`.
   Done when: every done criterion is covered by a unit, and each unit has its proof.
4. **Run the gate:** `python3 .build/check_docs.py brief`. Show the output.
   Done when: the only thing it lists is the owner's approval.
5. **Owner approval.** Ask the owner to reply with a line that says only `APPROVE BRIEF`. Ask only after they have read the brief and seen the `commands` set in `build.config.json`. The plugin records the approval from the owner's own message; you cannot record it, and a document you wrote without their answers is not approved by their silence or by "go ahead".
   Done when: `python3 .build/check_docs.py brief` prints `brief: complete`. The approval also locks those settings: after it, only the owner can loosen them (rule 11 in `SKILL.md`).

## Stage: build

Follow the unit loop in `playbooks/5-build.md`, steps 1 to 11, with two differences: units are read from `BRIEF.md`, and the log entry goes in its "Log" section. Stop after every unit.

## Stage: finish

Close each item in `RELEASE.md` with evidence (see "How items are closed" in `playbooks/6-harden.md`):

- **F1 Done criteria:** each line of the brief's done criteria checked by hand against the real thing.
- **F2 Secrets:** `python3 .build/verify.py --ci` passes its secrets check.
- **F3 Dependencies:** lockfile committed, audit command clean. If there are no dependencies, say so.
- **F4 Used for real:** the person it was made for used it once on their real task. Write what happened.

Then run `python3 .build/check_docs.py finish`.

## When to promote to the full size

Promote as soon as any of these becomes true. Reason: each one brings risks the small path does not check.

- It will store information about other people, or have accounts or login.
- It will take payments or call a paid service on behalf of users.
- Someone other than the owner will depend on it.
- It has grown past about five units, or needs more than one deployed part.

To promote: run `python3 SKILL/scripts/scaffold.py <folder> --name <name> --size full`. It adds the full documents, keeps `BRIEF.md`, and switches the gates. Carry the brief's content into `PRD.md` and `CONTRACT.md`, move the units into `BUILD_SEQUENCE.md`, then continue from the first open gate that `status.py` names.

## Principles that matter most here

- **Say what done means before starting.** A small tool with no done criteria never finishes; it just stops.
- **Thinnest working path first.** Even for a script: real input to real output before any polish.
- **Test first where there is behaviour.** One test that fails, then passes, is worth more than a careful read.
- **No secrets in the repository.** Small tools leak keys as easily as large ones.
- **Stop when it is done.** Out of scope means out.
