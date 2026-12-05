---
description: Run the checks for the current build unit and report. Does not fix anything.
argument-hint: "[--unit N]"
---

Verify the unit that is in progress. Report only. While this command runs, do not fix, edit or commit anything, even if a check fails. Reason: the owner must see the true state before anything changes.

1. Run `python3 .build/verify.py $ARGUMENTS` from the project root. Show its whole output exactly as printed. Do not summarise it and do not leave lines out.

2. If it printed `UNIT FAILED`, stop here. Say which checks failed, in one line each. If this is the second failure in a row for the same check, say so: the debugging playbook applies.

3. If it printed `MECHANICAL CHECKS PASSED`, do each `MANUAL` line it printed:
   - **run it:** perform exactly the action written there. Show the real output next to the expected result.
   - **live:** open the deployed address and check the pipeline run named there. Show what you saw.
   - If a line says the unit cannot be exercised yet, repeat that sentence. Never describe an output you did not see.

4. For the `CONFIRM` line: find each named access test in the test output and say whether it ran and passed. A named test that did not run is a failure.

5. End with exactly one of these lines:
   - `UNIT VERIFIED` only if every mechanical check passed, every MANUAL line was done and matched, and every access test ran and passed.
   - `UNIT FAILED: ` followed by each failure.
