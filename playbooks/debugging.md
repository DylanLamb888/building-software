# Debugging

**Read this when:** `/verify-unit` has failed twice in a row for the same check, a bug is reported, or a fix did not fix it.

**The rule:** find the cause before changing code. A fix made without knowing the cause is a guess, and guesses stack: each one changes the system and makes the real cause harder to see.

## Steps

1. **Stop changing things.** Undo any fix attempts that did not work, so the code is back to the state where the failure first appeared.
   Then look in this session's skill list for `mattpocock-skills:diagnosing-bugs` (or `diagnosing-bugs`); if it is there, load it with the Skill tool and use its loop for steps 2 to 5. The rule above, the failing test in step 6 and the three-fix limit still apply.
   Done when: `git status` shows only the unit's intended changes, and the skill was loaded or is not in the skill list.

2. **Reproduce with one command.** Find the single command that shows the failure every time: one test, one request, one script. If it fails only sometimes, find what differs between the runs (order, timing, data left over from another test) until it fails every time.
   Done when: you have a command, you ran it, and it failed. Show the output.

3. **Read the whole error.** Read every line of the message and the trace, top to bottom. State in one sentence what the system did and what it should have done.
   Done when: you can point to the exact line where the actual and the expected first differ, or say that you cannot yet.

4. **Shrink it.** Remove everything not needed to see the failure: other tests, other inputs, other parts. If it worked before, find the last commit where it worked (`git bisect` does this by halving) and read what changed.
   Done when: the failing case is as small as you can make it.

5. **One hypothesis, one test of it.** Say what you think the cause is and what you would see if you were right. Then check that one thing, by adding a print or a log line, or reading a value, without fixing anything yet.
   Done when: the check confirmed or ruled out the hypothesis. If ruled out, write it down and form the next one. Never test two ideas with one change.

6. **Write the failing test.** Once the cause is known, write a test that fails because of it. If the unit's existing test already does, that is the test.
   Done when: the test fails for exactly this cause.

7. **Fix the cause, not the symptom.** Make the smallest change that removes the cause. Do not add a special case that hides it, and do not change the test to match the wrong behaviour.
   Done when: the new test passes, and the command from step 2 passes.

8. **Run everything.** Run `/verify-unit`.
   Done when: it passes. Record in `AUDIT_LOG.md`: the symptom, the cause, the fix, and the test that now guards it.

## The three-fix limit

If three fixes in a row have failed, stop. Do not try a fourth. Three failed fixes mean the picture of the problem is wrong, not that the right patch has not been found yet. Tell the owner:

- what fails and the command that shows it,
- the three things tried and what each one showed,
- what you now think is wrong with the plan, the contract or the architecture.

Then the owner decides: rethink the unit, change the contract, run a spike, or ask for help.

## What not to do

- **Do not weaken the check.** Skipping the test, loosening the assertion, widening the scope or adding an allowlist entry makes the report green and leaves the bug.
- **Do not change several things at once.** If it then works, you do not know why. If it does not, you have made new problems.
- **Do not trust "it should work".** Look at the actual value.
- **Do not fix what you cannot reproduce.** A fix for a failure you cannot trigger cannot be shown to work.

## Common causes worth checking early

- The code under test is not the code that ran: an old build, a cached file, the wrong environment.
- A value is not what its name says: empty, missing, the wrong type, text where a number was expected.
- Tests share state: one leaves data that changes another.
- The environment differs: a setting present on one machine and absent in the pipeline.
- The contract and the code disagree, and the test follows one while the code follows the other.
