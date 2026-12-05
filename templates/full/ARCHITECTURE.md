# ARCHITECTURE: [project name]

<!-- How the system is put together and why. The contract says what the system promises; this file says how the parts deliver it. Update it when a unit adds a part or a decision changes. Keep it short enough to read in five minutes. Delete every guidance comment once its section is written. -->

## 1. Summary
<!-- One paragraph. What the system does, in terms of its main parts. -->

## 2. Stack decision
<!-- The stack is chosen here, from the requirements, not before. List the requirements that drive the choice (from PRD.md §6 and CONTRACT.md), the options considered, and the choice with its reason. When two options both meet the requirements, take the more proven one. Record the project's commands in build.config.json. -->

| Layer | Choice | Requirement it meets | Options rejected, and why |
|---|---|---|---|
| TODO | | | |

- **Login:** TODO <!-- the platform's or a well-known library's login. Never home-made. Or "no login: reason". -->
- **Encryption:** TODO <!-- the standard library or the platform's. Never home-made. Or "none needed: reason". -->

## 3. Diagram
<!-- A text diagram of the parts and the arrows between them. Example:

Browser ──request──> API function ──> Service ──> Database
                          │
                          └──> Outside service
-->

## 4. Parts

| Part | Its one job | Lives in | Talks to |
|---|---|---|---|
| TODO | | | |

## 5. Main flows
<!-- For each important happy path, the numbered steps a request takes through the parts. Start with the flow the tracer bullet will build. -->

### TODO flow name
1. TODO

## 6. Boundaries
<!-- Rules about what may depend on what, each with its reason. Example: "Screens never talk to the database directly; they call the server, because the server is where access is checked." -->

## 7. Environments
<!-- At least two, from the first unit onward: development (where building and testing happen) and production (what real users touch). For each: where it runs, where its data lives, who and what can change it. The build session holds development credentials only. Production changes only through the release pipeline and approved migrations. For something that is never deployed, write "One environment: reason". -->

| Environment | Runs at | Data lives in | Changed by |
|---|---|---|---|
| development | TODO | | |
| production | TODO | | |

## 8. Keys and secrets
<!-- Every key, token and password the system uses. "Public" means it is safe for anyone to read, including in browser code. "Server-only" means it must never reach a browser, a log or Git. Copy every server-only name into server_only_keys in build.config.json so the secret scan can watch for it. Write "None" under the table if the system uses no keys. -->

| Name | Public or server-only | Used by | Stored where |
|---|---|---|---|
| TODO | | | |

## 9. Platform checklists
<!-- For each hosting platform, database and paid service chosen above: the address of its official production or security checklist, and the date it was read. Its items are copied into RELEASE.md as P1, P2, ... and each must pass or be waived before launch. Write "None: reason" if no platform is used. -->

| Platform | Official checklist (address) | Read on |
|---|---|---|
| TODO | | |

## 10. Decisions

| Date | Decision | Options considered | Why this one |
|---|---|---|---|
| TODO | | | |

## 11. In the owner's words
<!-- The owner writes or dictates this at each milestone: how the system works, in a few sentences, without looking at the rest of the file. Keep earlier versions; the change between them shows what was learned. Until the first milestone, write "Not yet written." -->

---

## Review checklist (owner)

- [ ] Every stack choice names the requirement it meets.
- [ ] Every part has exactly one job.
- [ ] I can trace the main flow through the diagram with my finger.
- [ ] Each boundary rule has a reason I agree with.
- [ ] I know which keys are server-only and where each one is stored.
- [ ] I know what can change production, and that the build session cannot.
- [ ] For a change I can imagine, I know which part it would go in.
