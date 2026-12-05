# Stage 2: Contract

**Goal:** write down exactly what the system promises, so that code, tests and parallel sessions all work from the same words.
**Produces:** `CONTRACT.md`.
**Gate:** `python3 .build/check_docs.py contract`
**Companion skill:** before the first interview question, look in this session's skill list for `mattpocock-skills:grilling` (or `grilling`); if it is there, load it with the Skill tool. It changes how you ask; each step's "Done when" and the gate still decide.

A contract is the list of promises the system makes to whoever uses it: what goes in, what comes out, what can go wrong, and who is allowed.

## Steps

1. **Run** `python3 .build/status.py --require contract`. Read `PRD.md`.
   Done when: it does not print BLOCKED.

2. **Acceptance criteria (§1).** Turn each success criterion in `PRD.md` §7 into a numbered, checkable line. Add one line for each access promise ("a user cannot read another user's ...").
   Done when: every PRD success criterion maps to at least one line, and every line can be checked by hand.

3. **Conventions (§2).** Decide once, for the whole system: how the system knows who a caller is; the one shape every error takes; the limits (how often one caller may call, the largest input).
   Done when: each of the three lines is filled in, or removed with a reason.

4. **Data model (§3).** For each thing the system stores: a table of its fields, each with a type and where its value comes from. Then two lines: who may **Read** it and who may **Write** it. Start from "nobody" and add only who needs it.
   Done when: no field is "to be decided", and every stored thing has a Read line and a Write line. If nothing is stored, the section says "No stored data."

5. **Interfaces (§4).** An interface is one way of using the system from outside: a web endpoint, a command, a screen, a public function. For each: purpose, authentication, input, output, the table of named errors, and the happy path in one sentence (given, when, then).
   Done when: every must-have in the PRD is reachable through at least one interface; every interface that needs login names the error for a caller who is not logged in; every interface that changes data says what happens if the same request arrives twice.

6. **Sequencing (§5).** If sessions will work in parallel, say which session owns which folders. Otherwise write "One session at a time."
   Done when: the line is written.

7. **Read it as a stranger.** For each interface ask: could two developers build this differently and both claim to follow the contract? Where the answer is yes, the contract is vague there. Tighten it.
   Done when: you found and fixed at least the vague spots you can see, and told the owner which they were.

8. **Run the gate.** Show the output. Fix what it lists.
   Done when: the only thing it lists is the owner's approval.

9. **Owner review** with the checklist at the bottom of `CONTRACT.md`.
   Done when: the owner can say, for one interface, what goes in, what comes out and what can go wrong.

10. **Owner approval.** Ask the owner to reply with a line that says only `APPROVE CONTRACT`. Ask only after they have done the review. The plugin records the approval from the owner's own message; you cannot record it, and a document you wrote without their answers is not approved by their silence or by "go ahead".
    Done when: `python3 .build/check_docs.py contract` prints `contract: complete`.

## Principles for this stage

### 1. Promise first, code second
**Rule:** write what an interface promises before writing how it works.
**Why:** the promise is what tests check and what other parts rely on. Written first, it is shaped by what the user needs. Written after, it is shaped by whatever the code happened to do.
**Sketch:** "Given a signed-in user with two notes, when they list notes, then exactly those two are returned" exists before any handler does.
**Broken when:** the contract is filled in by reading the finished code.
**When not to apply:** a spike (a throwaway experiment to answer one question). Its code is deleted; only the answer is kept.

### 2. Check input once, at the edge, and keep the result
**Rule:** everything from outside is checked where it enters. Past that point the code works with a value that is known to be good.
**Why:** if checking is scattered, some path will forget it. If the check produces a trusted shape (a parsed date, a validated identifier) instead of a yes or no, the rest of the code cannot receive a bad one by accident. This idea is often called "parse, don't validate".
**Sketch:** the interface accepts text, turns it into a `NoteText` that is known to be 1 to 2000 characters, and everything inside takes only `NoteText`.
**Broken when:** the same "is this empty?" test appears in three places, or deep code handles "what if this is missing?".
**When not to apply:** values created inside the system and never touched by a caller.

### 3. Errors are part of the promise
**Rule:** every way an interface can fail has an exact name, a signal, and a stated cause.
**Why:** a caller can only handle a failure it can recognise. A named error can be tested. An unnamed one shows up in production as a crash or, worse, as a wrong answer that looks right.
**Sketch:** `NOT_FOUND`, `UNAUTHORIZED`, `INVALID_TEXT`, each with the condition that produces it.
**Broken when:** an errors table says "returns an error if something goes wrong".
**When not to apply:** never. A function that truly cannot fail says `none: reason`.

### 4. Access rules live with the data, and start from "nobody"
**Rule:** for each stored thing, say who may read it and who may write it. The rule is enforced where the data lives, and anything not allowed is refused.
**Why:** this is the most common way AI-built products have leaked people's data: the screens hid other users' records, but the database would give them to anyone who asked directly. A rule written next to the data model becomes a database rule and a test, not a hope.
**Sketch:** "Note. Read: only the owner. Write: only the owner." Then two tests: no login is refused; user A asking for user B's note is refused.
**Broken when:** access is described only in the screens ("the list shows your notes"), or a table has no rule at all.
**When not to apply:** data that is public by design. Say so: "Read: anyone."

### 5. The same request twice has the same effect as once
**Rule:** for every interface that changes something, decide what a repeat does, and write it down.
**Why:** networks retry, users double-click, and message services deliver twice. If a repeat creates a second order or sends a second payment, the system is wrong in a way nobody notices until it costs money. An operation that is safe to repeat is called idempotent.
**Sketch:** "Creating an order with the same request identifier returns the first order instead of making another."
**Broken when:** the contract is silent on repeats for anything that charges, sends or creates.
**When not to apply:** reads. They change nothing.

## Common failures at this stage

- Field names that differ between the data model and the interfaces.
- "Authentication: required" with no error row for a caller who is not logged in.
- A data model with no Read and Write lines because "the app handles that".
- Limits left out, so one caller can call a paid service without bound.
