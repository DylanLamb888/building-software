# [project name]

<!-- Keep this file under one page. It holds identity, stack, hard rules and pointers. Detail lives in the documents it points to; do not repeat them here. -->
[teaching line]
This project is built with the `building-software` skill. At the start of every session run `python3 .build/status.py` and work only on the stage it names.

## What this project is
<!-- Two or three sentences. -->

## Stack
<!-- Copy the choices from ARCHITECTURE.md §2 in one line each. The commands live in build.config.json. -->

## Never do
<!-- Each rule with its reason. A rule without a reason gets broken when the situation is unusual. The first four apply to every project; add this project's own. -->

- Never write a real key, token or password into a file that Git tracks, because Git history is permanent and readable by anyone with the repository.
- Never use a production credential in a build session, because one wrong command would then change what real users depend on. Production changes go through the release pipeline.
- Never weaken, skip or delete a test to make the checks pass, because the test is the only witness that the contract is met.
- Never say something works without having run its check in this session and shown the real output.

## Conventions
<!-- Naming, error shape, anything every file must follow. Point to CONTRACT.md §2 instead of repeating it. -->

## Sessions and ownership
<!-- Only if the project uses parallel sessions. Otherwise write "One session at a time." -->

## Verification
- After every unit, run `/verify-unit`. Do not commit if it prints UNIT FAILED.
- Then do the MANUAL lines it prints and show the real output.
- One unit is one commit, and only when the owner says so.

## Documents

| File | Read it when |
|---|---|
| `PRD.md` | Deciding whether something is in scope. |
| `CONTRACT.md` | Before writing or changing any interface, data shape or error. |
| `ARCHITECTURE.md` | Before adding a file or deciding where code goes. |
| `BUILD_SEQUENCE.md` | At the start of every unit. |
| `AUDIT_LOG.md` | At the end of every unit, to record it. |
| `RELEASE.md` | In the harden and ship stages. |
| `build.config.json` | To see or set this project's check, test and audit commands. |
