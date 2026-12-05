# Stage 1: Frame

**Goal:** agree what is being built, for whom, and how success will be checked, before anything is designed.
**Produces:** `PRD.md` (product requirements document).
**Gate:** `python3 .build/check_docs.py frame`
**Companion skill:** before the first interview question, look in this session's skill list for `mattpocock-skills:grilling` (or `grilling`); if it is there, load it with the Skill tool. It changes how you ask; each step's "Done when" and the gate still decide.

## Steps

1. **Run** `python3 .build/status.py --require frame`.
   Done when: it does not print BLOCKED.

2. **Find the person and the problem.** Ask who will use this and what they are trying to do when they reach for it. Ask what they do today instead. Keep asking until you can describe one real situation.
   Done when: sections 2 (Users) and 3 (Problem) each name a concrete person in a situation, and the problem is in that person's words.

3. **Write the vision.** Two or three sentences: what it is and why it should exist.
   Done when: the owner reads it and says "yes, that is it" without adding a clause.

4. **List features, then cut.** Collect everything the owner wants. Sort each into must have, should have or nice to have by one question: "Without this, is the problem still solved?" If yes, it is not a must-have.
   Done when: every must-have is one checkable line, and the must-have list is short enough to say aloud.

5. **Write out of scope.** Name what this will not do. Include every feature the owner was tempted by in step 4.
   Done when: the list holds at least the tempting things that were cut.

6. **Record constraints.** Limits that come from outside: where it must run, services it must work with, budget, deadline, how many people at once. Do not choose a language, framework or host here.
   Done when: every constraint is a fact about the world, not a tool preference. If the owner names a tool, record why they need it; the reason is the constraint.

7. **Write success criteria.** For each must-have, one statement that a person can check by hand: an action and the result expected, with a number where one applies.
   Done when: for each criterion you can say exactly what you would do to check it.

8. **List the data held about people** (section 8). Every piece of information about a real person that will be stored or passed on, why it is needed, and who can see it. If none, write "None".
   Done when: each item has a reason, and anything without a reason has been removed from the plan.

9. **Run the gate.** Show the output. Fix what it lists.
   Done when: the only thing it lists is the owner's approval.

10. **Owner review.** Ask the owner to go through the review checklist at the bottom of `PRD.md`.
    Done when: the owner has ticked each line or asked for a change.

11. **Owner approval.** Ask the owner to reply with a line that says only `APPROVE FRAME`. Ask only after they have gone through the checklist. The plugin records the approval from the owner's own message; you cannot record it, and a document you wrote without their answers is not approved by their silence or by "go ahead".
    Done when: `python3 .build/check_docs.py frame` prints `frame: complete`.

## Principles for this stage

When you apply one, name it and show it in this project's own terms.

### 1. Start from a person with a problem
**Rule:** describe a real person, in a real situation, with a difficulty, before describing any feature.
**Why:** a feature list with no person behind it cannot be judged. With a person, every later question ("do we need this?") has someone to ask on behalf of.
**Sketch:** "Sam runs a café and loses bookings because messages arrive in three places" leads to different software than "a messaging dashboard".
**Broken when:** the users section says "small businesses" or "everyone".
**When not to apply:** a tool only you will use. You are the person; write your own situation in one line.

### 2. Decide what it will not do
**Rule:** write the out-of-scope list with the same care as the feature list.
**Why:** software grows by small agreeable additions. Each one costs building, testing and explaining for as long as the product lives. A written "no" is the cheapest feature there is. (Programmers call this YAGNI: "you aren't gonna need it".)
**Sketch:** "No sharing, no teams, no mobile app in the first release."
**Broken when:** the out-of-scope section is empty, or lists only things nobody wanted.
**When not to apply:** never skipped; for a tiny tool, one line is enough.

### 3. Make success checkable
**Rule:** every success criterion names an action and an observable result.
**Why:** "works well" cannot be tested, so it cannot be finished. A checkable statement becomes an acceptance criterion in the contract and then a test.
**Sketch:** "A signed-in user sees their 50 newest messages within 5 seconds" rather than "the inbox is fast".
**Broken when:** a criterion contains words like "good", "fast", "easy" or "robust" with no number or action.
**When not to apply:** how something looks or feels cannot always be put in a number. Then name who judges and against what reference.

### 4. One clear idea
**Rule:** the product should be describable in one sentence that every feature serves.
**Why:** a product built around one idea is easier to use, to build and to explain than a larger one built from several good ideas that do not fit together. Leaving out a good feature that does not fit is part of the design.
**Sketch:** if the vision is "private notes", a public feed does not belong, however easy it would be.
**Broken when:** the vision needs "and also".
**When not to apply:** a deliberate collection of unrelated utilities. Say so in the vision.

### 5. Hold as little about people as you can
**Rule:** store a piece of personal information only if a must-have needs it.
**Why:** data you do not hold cannot leak, does not need protecting, and does not need a privacy notice. Every stored field about a person is a duty.
**Sketch:** if the product only needs to tell two users apart, it needs an identifier, not a date of birth.
**Broken when:** a field is collected "in case it is useful later".
**When not to apply:** never. If the answer is "None", write "None".

## Common failures at this stage

- Choosing the stack in the PRD. The stack is decided in stage 3, from the requirements.
- Must-haves that are really a second release.
- Success criteria copied from the feature list with "works" added.
- Section 8 left as "None" for a product that has accounts. An account is data about a person.
