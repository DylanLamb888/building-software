# BRIEF: [project name]

<!-- One page that replaces the PRD, contract, architecture and build sequence for a small piece of work: a script, a tool, one feature in an existing project. If the work grows past about five units, stores other people's data, or gets real users, promote it to the full size (see playbooks/small.md). Delete every guidance comment once its section is written. -->

## Goal
<!-- Two or three sentences: what this is and why it should exist. -->

## Who uses it
<!-- The person or people, and the situation they are in when they use it. -->

## Done criteria
<!-- A numbered list. Each line is checkable by hand: an exact action and the exact result expected. -->

1. TODO

## Out of scope
<!-- What this will not do. -->

## Stack
<!-- The language and tools, each with the requirement that led to it. When two options both fit, take the more proven one. Record the commands in build.config.json. -->

## Data and secrets
<!-- What data it reads, writes or stores, and who may see it. Every key or password it needs, and where each one is kept (never in a file Git tracks). Write "None" where nothing applies. -->

---

## Unit 1: TODO name

<!-- Unit 1 is the tracer bullet: the thinnest path from input to output that really runs. Add more units below in the same format. -->

- **What it is:** TODO
- **Kind:** behaviour
- **Tracer bullet:** yes
- **Files in scope:** TODO
- **Access tests:** TODO <!-- test names, or "none: reason" -->
- **Proof:**
  - Rung 1 static: TODO
  - Rung 2 tests: TODO
  - Rung 3 scope: only the files in scope change.
  - Rung 4 run it: TODO
  - Rung 6 live: TODO <!-- where it runs for real, or "not deployable: reason" -->
- **Status:** not started

---

## Log

One short entry per unit: date, what verify printed, the real result of the run-it check, the commit.
