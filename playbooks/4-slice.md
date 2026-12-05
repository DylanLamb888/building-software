# Stage 4: Slice

**Goal:** cut the work into small units that can each be built, checked and understood alone, in an order where every unit leaves something that runs.
**Produces:** `BUILD_SEQUENCE.md`.
**Gate:** `python3 .build/check_docs.py slice`

A unit is the smallest meaningful change that can be built, verified and committed on its own.

## Steps

1. **Run** `python3 .build/status.py --require slice`. Read `CONTRACT.md` and `ARCHITECTURE.md`.
   Done when: it does not print BLOCKED.

2. **Define Unit 1, the tracer bullet.** Pick the single most important happy path in `ARCHITECTURE.md` §5 and cut it to its thinnest form: one real input, through every layer the architecture names, to one real output. Unit 1 also sets up the toolchain, the two environments, the first deploy and the pipeline that runs the checks on every push.
   Done when: Unit 1 touches every layer, its rung 4 names an exact action and result, and its rung 6 names the deployed address and the pipeline run (or says `not deployable: reason`).

3. **List the remaining units as vertical slices.** Each unit adds one piece of behaviour a user or caller could notice, through whatever layers it needs. Order them so that each depends only on verified earlier units. Prefer the riskiest and least understood first.
   Done when: every acceptance criterion in `CONTRACT.md` §1 is covered by at least one unit, and no unit is "set up the database" or "build all the screens".

4. **Set the kind of each unit.** `behaviour`: built test first. `visual`: how something looks or moves, proved by a screenshot or render check named in rung 2. `spike`: a throwaway experiment to answer one question; its code is deleted afterwards.
   Done when: every unit has a kind, and every spike says the question it answers.

5. **Name the files in scope** for each unit, in backticks: the folders or files it may create or change.
   Done when: the scopes are narrow enough that a change outside would be a surprise.

6. **Agree where the tests attach.** For each unit, tests call the system through an interface from the contract (or the nearest stable boundary from the architecture), not through internal helpers. Name the tests in rung 2 after the contract lines they check.
   Done when: the owner has agreed, for the first two or three units, which interface the tests call.

7. **Name the access tests.** For every unit that adds or touches an interface with "Authentication: required", or a stored thing with an owner, name two tests: one proving a caller who is not logged in is refused, one proving user A cannot reach user B's data. For units with neither, write `none: reason`.
   Done when: every unit has an Access tests line.

8. **Fill in the proof** for each unit: rungs 1 to 4, written before any code exists. Rung 4 is an exact action and the exact result expected.
   Done when: for the next unit, you can say what "verified" will look like.

9. **Size check.** A unit that needs more than about a day of work, more than about five files, or the word "and" in its name is two units. Split it.
   Done when: no unit fails the check, or the owner accepted the exception.

10. **Run the gate.** Show the output. Then the owner review with the checklist in `BUILD_SEQUENCE.md`.
    Done when: the only thing it lists is the owner's approval.

11. **Owner approval.** Ask the owner to reply with a line that says only `APPROVE SLICE`. Ask only after they have done the review. The plugin records the approval from the owner's own message; you cannot record it, and a document you wrote without their answers is not approved by their silence or by "go ahead".
    Done when: `python3 .build/check_docs.py slice` prints `slice: complete`.

## Principles for this stage

### 1. Slice vertically
**Rule:** each unit goes through all the layers it needs and delivers one thing that can be seen working.
**Why:** building layer by layer (all the data first, then all the logic, then all the screens) means nothing runs until the end, and that is when you learn the layers do not fit. A vertical slice proves the fit every time.
**Sketch:** "a user creates one note and sees it" (screen, handler, storage) rather than "the notes table".
**Broken when:** a unit's rung 4 says "cannot be exercised yet" and so do the two after it.
**When not to apply:** a pure library with one layer. Slice by behaviour instead.

### 2. Fire a tracer bullet first
**Rule:** the first unit is the thinnest possible path through the whole system, real at every layer, and deployed.
**Why:** a tracer bullet shows where the shots land while there is still time to adjust the aim. The unknowns of a project are mostly in the connections: login to database, code to host, repository to pipeline. Finding them in week one costs an afternoon. Finding them at launch costs the launch.
**Sketch:** one screen with one button that stores one row and shows it back, live at a real address, with the checks running on every push.
**Broken when:** deployment, the pipeline or the second environment is a later unit.
**When not to apply:** something that is never deployed. Then "live" is wherever it really runs, and rung 6 says so.

### 3. A skeleton is kept; a spike is thrown away
**Rule:** the tracer bullet is production code, built with full care, and everything later hangs on it. A spike is a quick experiment to answer one question, and its code is deleted once the answer is known.
**Why:** mixing them is costly both ways. Careful spikes waste time on code that will be deleted. Careless skeletons become the foundation.
**Sketch:** "Spike: can the mail service deliver within two seconds? Answer recorded, code deleted." Then a normal unit builds it properly.
**Broken when:** spike code is still in the repository two units later.
**When not to apply:** when you already know the answer, skip the spike.

### 4. Small steps
**Rule:** make each unit as small as it can be while still being checkable by itself.
**Why:** the time to find a mistake grows with the amount changed since things last worked. Small units keep that amount small, keep reviews readable, and make undoing cheap.
**Sketch:** "list notes" and "delete a note" are two units even though they share a screen.
**Broken when:** a unit's change is too long to read in one sitting.
**When not to apply:** do not split below the point where a piece can be verified alone.

### 5. Name the proof before the work
**Rule:** write how each unit will be proved before building it.
**Why:** a proof chosen after the work tends to be whatever the work can pass. Chosen before, it defines done, and it gives the builder (human or AI) a target it can check for itself.
**Sketch:** "Rung 4: sign in as the test user, create a note 'milk', reload the page; the note is listed."
**Broken when:** rung 4 says "check that it works".
**When not to apply:** never. A unit that truly cannot be run yet says why.

### 6. Tests attach at the promises
**Rule:** tests call the system through the interfaces the contract defines, and expect what the contract says.
**Why:** tests tied to internal details break whenever the insides are improved, which teaches everyone to distrust or delete them. Tests tied to promises stay true while the insides change, and that is exactly when they are needed.
**Sketch:** the test calls "create note" and "get note" as a caller would. It does not look inside the store.
**Broken when:** renaming a private helper breaks ten tests.
**When not to apply:** a hard calculation deep inside may earn its own direct tests. That is a decision; write it in the unit.

## Common failures at this stage

- Unit 1 is "project setup" with nothing a user could run.
- Units ordered by layer rather than by behaviour.
- Access tests left as "none" on a unit that reads a user's data.
- Proof lines that restate the unit's description.
