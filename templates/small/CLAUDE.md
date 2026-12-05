# [project name]
[teaching line]
This project is built with the `building-software` skill (small size). At the start of every session run `python3 .build/status.py` and work only on the stage it names. Everything about the project is in `BRIEF.md`.

## Never do

- Never write a real key, token or password into a file that Git tracks, because Git history is permanent.
- Never weaken, skip or delete a test to make the checks pass, because the test is the only witness that the brief is met.
- Never say something works without having run its check in this session and shown the real output.

## Verification
- After every unit, run `/verify-unit`. Do not commit if it prints UNIT FAILED.
- Then do the MANUAL lines it prints and show the real output.
- One unit is one commit, and only when the owner says so.
