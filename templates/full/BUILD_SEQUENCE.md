# BUILD SEQUENCE: [project name]

<!-- The order of work. Each unit is the smallest meaningful change that can be built, verified, understood and committed on its own. No unit starts until its Proof is filled in. A build session works on exactly one unit at a time. Unit 1 is always the tracer bullet: the thinnest possible path through every layer, ending deployed with the checks running on every push. Delete every guidance comment once the units are written. -->

## Unit format

Every unit uses exactly these lines, because the scripts read them.

```
## Unit N: name

- **What it is:** one or two sentences.
- **Kind:** behaviour | visual | spike
- **Tracer bullet:** yes (Unit 1 only) | no
- **Contract sections:** the parts of CONTRACT.md this unit implements.
- **Depends on:** earlier units that must be verified first, or "none".
- **Files in scope:** `folder/` `file.ext` (in backticks). Anything else changing is a scope failure.
- **Access tests:** names of the tests that prove (a) a caller who is not logged in is refused and (b) user A cannot reach user B's data. Or "none: reason".
- **Proof:**
  - Rung 1 static: what the static check must show.
  - Rung 2 tests: the tests this unit adds, each named after the contract line it checks.
  - Rung 3 scope: only the files in scope change.
  - Rung 4 run it: the exact action, and the exact result expected. Or "cannot be exercised yet: reason".
  - Rung 6 live: (Unit 1 only) the deployed address and the pipeline run that must be green. Or "not deployable: reason".
- **Status:** not started | in progress | verified YYYY-MM-DD commit
```

Kinds: **behaviour** units are built test first. **visual** units are proved by a screenshot or render check named in rung 2. **spike** units are throwaway experiments: their code is deleted and only what was learned is kept.

---

## Unit 1: TODO tracer bullet name

- **What it is:** TODO <!-- the thinnest path through every layer: one real request in, one real result out, deployed -->
- **Kind:** behaviour
- **Tracer bullet:** yes
- **Contract sections:** TODO
- **Depends on:** none
- **Files in scope:** TODO
- **Access tests:** TODO
- **Proof:**
  - Rung 1 static: TODO
  - Rung 2 tests: TODO
  - Rung 3 scope: only the files in scope change.
  - Rung 4 run it: TODO
  - Rung 6 live: TODO
- **Status:** not started

---

## Review checklist (owner)

- [ ] Unit 1 touches every layer and ends deployed, with the checks running on every push.
- [ ] Each unit can be finished and checked without the next one existing.
- [ ] Each unit that touches protected data names its two access tests.
- [ ] Each rung-4 check names an exact action and an exact expected result.
- [ ] I can say, for the next unit, what "verified" will look like.
