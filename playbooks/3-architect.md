# Stage 3: Architect

**Goal:** choose the stack from the requirements, decide the parts and how they connect, and set up the safety basics (environments, keys, checks) before any code exists.
**Produces:** `ARCHITECTURE.md`, a filled `build.config.json`, the project's `CLAUDE.md`.
**Gate:** `python3 .build/check_docs.py architect`
**Companion skills:** if available, load `mattpocock-skills:research` before choosing a library or platform (steps 3 and 7), and `mattpocock-skills:codebase-design` for the parts and boundaries (step 4). If a design question cannot be settled by talking, `mattpocock-skills:prototype` builds a throwaway answer: build it in a scratch folder outside the project, and copy nothing from it in. It changes how the step is done; each step's "Done when" and the gate still decide.

## Steps

1. **Run** `python3 .build/status.py --require architect`. Read `PRD.md` §6 and `CONTRACT.md`.
   Done when: it does not print BLOCKED.

2. **List what the stack must do.** From the constraints and the contract, write the requirements that limit the choice: where it runs, what it must talk to, how many users, what must be stored, anything about speed or cost.
   Done when: you have a short list, and every item traces to a line in the PRD or contract.

3. **Choose the stack (§2).** For each layer the project needs (language, framework, data storage, hosting, login, test runner), name two or three options, check each against the list from step 2, and choose. When more than one fits, take the most proven: widely used, well documented, boring. Look up current documentation for anything you are not sure is current; do not rely on memory for versions or platform features.
   Done when: every choice names the requirement it meets, and the owner has agreed. Login is the platform's or a well-known library's. Encryption is a standard library's.

4. **Parts, diagram, flows, boundaries (§1, §3 to §6).** Name each part and its one job. Draw them as a text diagram. Walk the main happy path through the parts as numbered steps. State what may depend on what, with a reason for each rule.
   Done when: every interface in the contract lands in a named part, and the owner can trace the main flow through the diagram.

5. **Environments (§7).** Two from the start: development and production, with separate data. Write where each runs and what can change it.
   Done when: the table says the build session changes development only, and production changes only through the release pipeline and approved migrations. (A migration is a recorded, ordered change to a database's structure.) For something never deployed, the section says "One environment" and why.

6. **Keys and secrets (§8).** List every key, token and password the system will need. Mark each public or server-only. Say where each is stored: a local environment file that Git ignores in development, the platform's secret store in production.
   Done when: every server-only name is also in `server_only_keys` in `build.config.json`, every folder whose files reach a browser is in `browser_paths`, and one string that appears only in production values (such as the production database host) is in `production_markers`.

7. **Platform checklists (§9).** For each hosting platform, database and paid service chosen: find its official production or security checklist, fetch it, and read it. Record the address and today's date. Copy its items into `RELEASE.md` under "Platform items" as `P1`, `P2`, and so on.
   Done when: each platform has a row with an address you fetched in this session, and `RELEASE.md` holds its items. If a platform has no such page, say so and list what you used instead.

8. **Set the commands.** Fill `commands` in `build.config.json`: `static` (the type or syntax check), `test`, `audit` (the dependency vulnerability check). See `reference/config.md`. If the toolchain is not installed yet, set them to the commands the tracer bullet will make real.
   Done when: all three are set, or set to `skip: reason` with a reason the owner accepts. A skipped static or test check keeps the release gate open, and so does a skipped audit in a project that has dependencies.

9. **Write `CLAUDE.md`.** One page: what the project is, the stack in a few lines, the never-do rules with reasons, the conventions.
   Done when: a new session reading only `CLAUDE.md` would know the rules and where to look for the rest.

10. **Record decisions (§10).** One row for each real choice made in this stage: what was chosen, what was rejected, why.
    Done when: a reader in six months could tell why the stack is what it is.

11. **Run the gate.** Show the output. Then the owner review with the checklist in `ARCHITECTURE.md`.
    Done when: the only thing it lists is the owner's approval.

12. **Owner approval.** Ask the owner to reply with a line that says only `APPROVE ARCHITECT`. Ask only after they have done the review and seen the `commands` and `production_markers` set in `build.config.json`. The plugin records the approval from the owner's own message; you cannot record it, and a document you wrote without their answers is not approved by their silence or by "go ahead".
    Done when: `python3 .build/check_docs.py architect` prints `architect: complete`. The approval also locks those settings: after it, only the owner can loosen them (rule 11).

## Principles for this stage

### 1. The stack follows the requirements; ties go to the proven
**Rule:** choose each tool because a written requirement needs it. Between tools that both fit, choose the one more people have used for longer.
**Why:** every tool brings its own failures. A proven tool's failures are known and documented, and both people and AI models have seen its problems solved many times. A new tool's failures will be found by you, in production.
**Sketch:** "Postgres, because the contract needs per-row access rules and the host provides it" is a reason. "Because it is popular this year" is not.
**Broken when:** the stack was fixed before the PRD existed, or a choice has no requirement next to it.
**When not to apply:** when learning a specific tool is itself the goal. Write that down as the requirement.

### 2. Each part has one job and hides one decision
**Rule:** split the system so that each part does one kind of work, and so that each decision likely to change (which database, which outside service, which format) is known to exactly one part.
**Why:** change is the main cost of software. When a decision is known in one place, changing it touches one place. This is separation of concerns and information hiding.
**Sketch:** only the "store" part knows how notes are kept. Everything else asks the store.
**Broken when:** a change to the database's shape needs edits in screens, handlers and tests alike.
**When not to apply:** a script of fifty lines. One file is one part.

### 3. Dependencies point inward
**Rule:** the core rules of the product know nothing about the web framework, the database or outside services. Those outer parts depend on the core, never the reverse. Each outside service sits behind a small boundary the project owns.
**Why:** the core rules are the valuable, slow-changing part. If they do not depend on tools, they can be tested without a network, and a tool can be swapped without rewriting them. This shape is called hexagonal or clean architecture.
**Sketch:** the rule "a note has at most 2000 characters" is a plain function. The web handler calls it. It never calls the web handler.
**Broken when:** business rules sit inside route handlers or database queries, or a test of a rule needs a live service.
**When not to apply:** a thin tool that is mostly glue between two services. There is no core to protect.

### 4. Deep parts: a small face with much behind it
**Rule:** prefer a part that offers a few simple operations and does a lot of work for each, over many small parts that each do little.
**Why:** every operation a part exposes is something its users must learn. A deep part gives much for little learning. Many shallow parts move the complexity into how they connect, where it is harder to see.
**Sketch:** `store.save(note)` hides connection handling, retries and formats. Callers know one line.
**Broken when:** using a part needs five calls in the right order, or most functions only pass their arguments to another function.
**When not to apply:** do not merge parts with different jobs to look deep. One job comes first.

### 5. Simple means not tangled, which is different from easy
**Rule:** judge a design by how many things are braided together, not by how quick it was to start.
**Why:** an easy start (one tool that does everything, one object that knows everything) often ties unrelated things together, and tangled things must be understood and changed together forever. Keeping things apart costs a little now and saves it every later change.
**Sketch:** who the caller is and what a note contains are separate facts handled by separate code, even if one helper could do both.
**Broken when:** a change to how login works breaks how notes are saved.
**When not to apply:** throwaway code that will be deleted this week.

### 6. Settings and secrets live in the environment; give each actor the least it needs
**Rule:** anything that differs between development and production, and every secret, is read from the environment, never written in code. Each key and each session gets only the access its job needs.
**Why:** code is copied, shared and stored forever in Git history; a secret in code is a secret published. And the damage any mistake can do is limited by what the one making it is allowed to touch. An AI build session that cannot reach production cannot break production.
**Sketch:** the code reads `DATABASE_URL` from the environment. In development it points at a local database; the production value exists only in the host's secret store.
**Broken when:** a key appears in a source file, a browser bundle or a log; or the build session's environment file contains a production address.
**When not to apply:** never, for secrets. Public identifiers that are meant to be seen may be in code; mark them public in §8.

## Common failures at this stage

- Choosing the stack the model knows best instead of the one the requirements point to.
- One environment "for now". The first real user then shares a database with every experiment.
- A key listed in §8 but missing from `server_only_keys`, so the scan cannot watch for it.
- Platform checklist recorded from memory instead of fetched and read.
