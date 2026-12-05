# Stage 5: Build

**Goal:** build one unit at a time, test first, and prove each before the next begins.
**Produces:** code, tests, one `AUDIT_LOG.md` entry and one commit per unit.
**Gate:** every unit in `BUILD_SEQUENCE.md` has status `verified` (spikes excepted).

One unit goes through every step below, in order. Do not skip a step because the unit looks small.

## The unit loop

1. **Gate in.** Run `python3 .build/status.py --require build`. Read the project's `CLAUDE.md`, the next unit's entry in `BUILD_SEQUENCE.md`, and the contract sections it names. Check that the units it depends on are `verified`. Set its status to `in progress`.
   Done when: you have told the owner, in three lines, what the unit does, its happy path, and how it will be proved.

2. **Plan.** List the files to create or change, the tests to write, and the order. Keep it short enough to read in a minute. Wait for the owner's go-ahead.
   Done when: every file in the plan is inside the unit's files in scope. If one is not, stop: the unit's entry is wrong and the owner decides.

3. **Red: write one failing test.** Before the unit's first test, look in this session's skill list for `mattpocock-skills:tdd` (or `tdd`); if it is there, load it with the Skill tool and use its loop for steps 3 to 6. Take the first behaviour from the unit's rung 2. Write a test that calls the interface as a real caller would and expects what the contract says. Run it. Read the failure.
   Done when: the test fails, and it fails for the expected reason (the behaviour is missing), not because of a typo, a missing import or a wrong path. Show the failure message. For the unit's first test: the `tdd` skill was loaded, or it is not in the skill list.

4. **Green: make it pass.** Write the least code that makes this test pass.
   Done when: this test passes and every earlier test still passes.

5. **Refactor.** With all tests passing, improve the shape of the code without changing what it does: remove duplication of knowledge, fix names that mislead, split what does two jobs. Run the tests again.
   Done when: tests pass, and you can say what you improved or that nothing needed it.

6. **Repeat 3 to 5** for each behaviour in rung 2, including the named access tests and at least one named error from the contract.
   Done when: every test named in the unit's entry exists and was seen to fail before it passed.

7. **Verify.** Run `/verify-unit`. Show its whole output. If it prints `UNIT FAILED`, find the cause and fix it; never weaken, skip or delete a test to get a pass. On a second failure of the same check, stop and read `playbooks/debugging.md`.
   Done when: it prints `MECHANICAL CHECKS PASSED`, each MANUAL line has been done with its real output on screen, and each access test was seen in the test output.

8. **Walk through.** Show the owner the 10 to 20 lines that matter most, with a one-line note on each, and say how we know the unit works.
   Done when: the owner has seen the lines and the evidence.

9. **Review.** Check this unit's changes against the review questions below. Report up to three principles that visibly applied and any problem found. Propose the smallest fix for each problem; after any fix, run `/verify-unit` again.
   Done when: the report is written, including a "not checked" line.

10. **Record.** Write the unit's entry in `AUDIT_LOG.md`. Set the unit's status to `verified YYYY-MM-DD`. A passing `verify.py` wrote the unit's receipt in `.build/receipts/`; without it the build gate does not count the unit. If the unit added a part, a key, an environment or a decision, update `ARCHITECTURE.md`.
    Done when: the entry holds the real verify result and the real run-it output.

11. **Stop.** Report to the owner and ask whether to commit. One unit is one commit; suggest the message. The hook runs the checks again at the commit and refuses it if they fail. After the commit, add its short hash to the unit's status; that small change goes into the next commit. Do not start the next unit in the same turn.
    Done when: the owner has answered.

## What Unit 1 adds

The tracer bullet also makes the project's machinery real. Before Unit 1 can be verified:

- The toolchain is installed and the commands in `build.config.json` really run. A lockfile (the file that records the exact version of every dependency) is committed.
- Development and production exist as separate environments with separate data. The build session's environment file holds development values only. The owner, not the session, enters production secrets in the platform's own dashboard.
- A pipeline runs `python3 .build/verify.py --ci` on every push. A starting file is at `SKILL/templates/optional/ci-github-actions.yml`; fill in its toolchain step.
- The thin slice is deployed through that pipeline, and rung 6 was checked at the real address.

## Kinds of unit

- **behaviour:** the loop above, test first.
- **visual:** where the result is how something looks or moves, a test written first proves little. Build it, then capture the proof named in rung 2 (a screenshot, a rendered frame, a recording) and compare it to the design documents. Any logic behind the visuals is still built test first.
- **spike:** no tests, no review. Work in a scratch folder or branch. End by writing the answer to the spike's question in `AUDIT_LOG.md` and deleting the code.

## Review questions (step 9)

**Three standards**
- Scale: is any value or rule written in more than one place? Would the next unit fit without rewriting this one?
- Security: is any secret in code or a log line? Is all outside input checked at the edge? Can any path reach stored data without the caller check and the owner check?
- Understanding: can each new file be traced to a line in the contract or the unit's entry?

**The code**
- Is there a simpler way to meet the same contract lines?
- Does anything exist that no contract line or current unit needs?
- Is the same knowledge written twice?
- Does each new file do one kind of job?
- Can a caller use each new function without knowing its insides?

**The tests**
- Does each test assert something that would fail if the behaviour were wrong?
- Do expected values come from the contract, or were they computed the same way the code computes them?
- Do errors use the contract's exact names?

## Principles for this stage

### 1. Red, green, refactor
**Rule:** write a failing test, make it pass with the least code, then tidy. One small cycle at a time.
**Why:** the failing test proves the test can fail, which is the only reason to trust it when it passes. The least code keeps you from building what no test asked for. Tidying with passing tests means you can improve the design without fear.
**Sketch:** test "empty text is refused with INVALID_TEXT" fails; add the check; it passes; then merge the two length checks into one.
**Broken when:** tests are written after the code and have never been seen to fail.
**When not to apply:** visual units and spikes, as described above.

### 2. Watch the test fail for the right reason
**Rule:** before writing the code, run the new test and read why it fails.
**Why:** a test can pass for the wrong reasons: it calls nothing, asserts nothing, or checks a value that is always true. Such a test is worse than no test, because it reports safety that does not exist. Seeing the expected failure first rules this out.
**Sketch:** expected: "got 200, wanted 401". Not acceptable: "module not found".
**Broken when:** a new test passes the first time it is run.
**When not to apply:** a test added to pin down behaviour that already exists. Then break the behaviour on purpose once and see the test fail.

### 3. A test states the promise; it does not repeat the code
**Rule:** the expected value in a test comes from the contract or a worked example, never from running the same calculation the code runs.
**Why:** if the test computes its answer the way the code does, both are wrong together and the test still passes.
**Sketch:** "the total of 19.99 and 5.01 is 25.00", written out, rather than `expect(total).toBe(a + b)`.
**Broken when:** the test body looks like the function body.
**When not to apply:** never.

### 4. The simplest thing that passes
**Rule:** write the plainest code that meets the contract lines of this unit. Add nothing for a future that has not been asked for.
**Why:** every line must be read, tested and maintained. Guesses about the future are usually wrong, and the unused flexibility gets in the way of the change that actually comes. (KISS: keep it simple. YAGNI: you aren't gonna need it.)
**Sketch:** one function with one `if`, not a configurable strategy with one strategy.
**Broken when:** the unit contains options, layers or parameters that no test uses.
**When not to apply:** the contract's access and error rules are never "extra", however small the unit.

### 5. One fact, one place
**Rule:** each piece of knowledge (a limit, a rule, a name, a format) is written in exactly one place and used from there.
**Why:** when a fact lives in two places, one day only one of them is updated. (DRY: don't repeat yourself.) This is about knowledge, not about text that looks alike: two pieces of code that happen to match but mean different things should stay separate.
**Sketch:** the 2000-character limit is one named value, used by the check, the error message and the test.
**Broken when:** changing a limit means searching for a number.
**When not to apply:** do not merge on first sight. Wait until the same knowledge shows up a third time, or you are sure it is the same fact.

### 6. Tidy when the code tells you to
**Rule:** after each green, look for the usual signs of trouble and fix the ones you see: a function too long to hold in your head, a name that no longer says what the thing does, the same fact in two places, a function that mostly uses another part's data, a parameter list that keeps growing.
**Why:** small tidying, done while the code is fresh and the tests are passing, costs minutes. The same mess found months later costs days, and by then it has been copied.
**Sketch:** `handle()` grew to do checking, storing and formatting; split it into three while all tests pass.
**Broken when:** "we will clean it up later" appears in the log twice.
**When not to apply:** do not tidy code outside the unit's scope. Note it for a later unit.

### 7. Every dependency is a decision
**Rule:** before adding a library, say what it is for and why writing it yourself is worse. Record it in the unit's log entry. Commit the lockfile.
**Why:** a dependency is code you run but did not read, kept up by people you do not know. Each one is a way for a vulnerability or a breaking change to reach your users. Some are well worth it. None is free.
**Sketch:** "added `argon2` for password hashing: never write this yourself" is a good entry. A date library for one subtraction is not.
**Broken when:** the dependency list grows and nobody can say why an entry is there.
**When not to apply:** never skip the reason, even for the obvious ones.

## If something unexpected happens

Stop and tell the owner what you found before changing the plan: the contract and the code disagree, a library behaves differently from what the contract assumed, an earlier unit's test starts failing. Unexpected evidence usually means the plan is wrong, and the owner decides what changes.
