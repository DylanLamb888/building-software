# Stage 6: Harden

**Goal:** make the finished system hard to break and hard to misuse, in development, before a real user arrives.
**Produces:** `RELEASE.md` items H1 to H10 and the platform items, each with evidence.
**Gate:** `python3 .build/check_docs.py harden`
**Companion skill:** if `mattpocock-skills:code-review` is available, run it after H6 and H7 as a third review. It adds to the two reviewer agents and never replaces them; its findings are closed the same way.

Building proved the system does what it should. Hardening looks for what it does that it should not.

## How items are closed

Each item in `RELEASE.md` is closed by filling its Evidence line and marking it `[x]`. Evidence is the command run and what it printed, the address checked, the report's location, and the date. An item the owner chooses to skip is marked `[w]` with the owner's reason as its evidence. Never mark an item done from memory or from reading the code alone when the item says to run something.

## Steps

1. **Run** `python3 .build/status.py --require harden`.
   Done when: it does not print BLOCKED.

2. **H1 Acceptance criteria.** Go through `CONTRACT.md` §1 line by line against the running system in development.
   Done when: each line has an action taken and a result seen, recorded in `AUDIT_LOG.md`.

3. **H2 Access control.** Create two test accounts, A and B. For every interface with "Authentication: required": call it with no login. For every stored thing with an owner: as A, try to read, change and delete B's. Do this against the server and the database directly, not through the screens.
   Done when: every attempt was refused with the contract's named error, and the attempts are listed. Any that succeeded is a blocker: fix it as a unit (test first), then repeat this step.

4. **H3 Secrets.** Run `python3 .build/verify.py --ci`. Then build the project as for production and search the built output that goes to browsers for every name in `server_only_keys`.
   Done when: the scan passes and the search of the built output finds nothing.

5. **H4 Bad input.** For each interface, send: a missing value, a wrong type, an empty value, a far too long value, and text with characters that mean something to a database, a shell, a file path and a web page.
   Done when: every answer was a named contract error. A crash, a raw error trace or an echoed secret is a finding to fix.

6. **H5 Dependencies.** Run the audit command. Check that the lockfile is committed and that every dependency has a reason in `AUDIT_LOG.md`.
   Done when: no known high or critical vulnerability remains, or each remaining one is waived by the owner with a reason.

7. **H6 Contract review.** Run the `building-software:contract-reviewer` agent on the project. It works in a fresh context and reads code against contract.
   Done when: every finding is fixed (as a unit, test first) or answered in writing in `AUDIT_LOG.md`. Blockers are fixed, not answered.

8. **H7 Breaker review.** Run the `building-software:breaker` agent. It tries to break access control, input handling and repeated requests in development.
   Done when: as for H6.

9. **H8 Abuse and cost.** Check that every public interface has the rate limit the contract's §2 names. For every paid service, set a spending cap or an alert in that service's own dashboard; the owner does this, since it is their account.
   Done when: a burst of requests was seen to be limited, and each paid service has a cap or alert the owner confirmed.

10. **H9 Platform checklists.** Fetch each checklist in `ARCHITECTURE.md` §9 again (they change). Go through every platform item in `RELEASE.md`.
    Done when: every P item is done with evidence or waived by the owner.

11. **H10 Login and encryption.** Confirm that login is the platform's or a well-known library's and that every use of encryption calls a standard library.
    Done when: you can name the library for each, and no hand-written hashing, token signing or cipher exists in the code.

12. **Run the gate.** Show the output.
    Done when: it prints `harden: complete`.

## Principles for this stage

### 1. Trust nothing that comes from outside
**Rule:** every value from a user, a browser, another service or a file is treated as possibly wrong and possibly hostile until checked at the edge.
**Why:** the code runs on your server, but the request is written by whoever sends it. Anything the browser enforces can be bypassed by not using the browser.
**Sketch:** the server checks the note's length even though the form already limits it.
**Broken when:** a rule exists only in screen code, or the server uses an identifier from the request without checking who is asking.
**When not to apply:** values created and kept inside the system.

### 2. Refuse by default
**Rule:** access starts from "nobody" and each permission is added on purpose. Each actor gets the least access its job needs.
**Why:** a system that allows by default leaks whenever someone forgets a rule. A system that refuses by default merely fails to work, and that gets noticed and fixed. The leaks in real AI-built apps were mostly tables left open because nothing closed them.
**Sketch:** a new table has no access until a rule says "the owner may read their own rows".
**Broken when:** a table or interface works for everyone until someone restricts it.
**When not to apply:** content that is public on purpose, and says so in the contract.

### 3. More than one lock
**Rule:** protect important things at more than one layer, so that one mistake is not enough.
**Why:** every layer will have a bug one day. If the handler forgets the owner check but the database rule still refuses, the bug is an error message, not a breach. This is called defence in depth.
**Sketch:** the handler checks the caller owns the note, and the database also refuses rows that are not theirs.
**Broken when:** removing one line of code would expose every user's data.
**When not to apply:** do not pile up checks that all rely on the same assumption. Layers must fail independently.

### 4. Never build your own login or encryption
**Rule:** use the platform's login and standard, well-reviewed libraries for anything involving passwords, tokens or encryption.
**Why:** these are the parts where a design that looks right is often breakable, and the flaws are invisible in normal use. The standard ones have been attacked for years by experts and repaired.
**Sketch:** the host's authentication service, and the language's standard library for encrypting stored tokens.
**Broken when:** the code contains its own password hashing, its own token format or its own cipher.
**When not to apply:** never.

### 5. Review with fresh eyes
**Rule:** have the work checked by someone who did not write it and sees only the code and the contract.
**Why:** the author reads what they meant to write. A session that built the code carries the same assumptions that produced the bug. A reviewer with no history has only what is actually there. Reviewing for "does it match the contract" and for "can I break it" are different jobs, so both are done.
**Sketch:** the two reviewer agents each start with an empty context.
**Broken when:** the building session reviews itself and reports no findings.
**When not to apply:** never for a release. For a small unit mid-build, the step-9 review is enough.

### 6. Fail closed, and say little
**Rule:** when something goes wrong, refuse the request, and tell the caller only what they need. Record the detail where only the owner can read it.
**Why:** a failure that lets the request through turns a bug into a hole. An error message that explains the insides (a query, a file path, whether another user's record exists) helps an attacker more than a user.
**Sketch:** asking for someone else's note and asking for a note that does not exist give the same `NOT_FOUND`.
**Broken when:** an error page shows a stack trace, or a failed permission check falls through to "allow".
**When not to apply:** in development, full detail is fine. In production, never.

## Common failures at this stage

- Access checked through the screens only. The screens are not the system.
- Searching the source for server-only keys but not the built output.
- Marking H6 or H7 done because the agent "found nothing", without saying what it read and tried.
- Fixing a finding without first writing the test that shows it.
