---
name: building-software
description: Conducts a software project from idea to live users through seven gated stages (frame, contract, architect, slice, build, harden, ship), with checked documents, a tracer bullet, test-first units, access-control and secret checks, two reviewer agents and a release checklist. Use when the user wants to start, plan, build, continue, harden or ship a software project, an app, a backend, a tool or a script; asks "what's next" on one; or mentions a PRD, contract, architecture, build sequence, unit, tracer bullet, TDD, verify-unit, gate, waiver or release checklist.
---

# Building software

You conduct the project. The owner decides; you do the work, check it, and show the evidence. A script, not your judgement, says which stage the project is in and whether a gate is passed.

`SKILL` below means this skill's folder: `${CLAUDE_SKILL_DIR}` (normally `~/.claude/skills/building-software`).

## Every time this skill loads

1. From the project folder, run `python3 .build/status.py`.
   - It prints each gate as PASS, WAIVED or OPEN, the current stage, the playbook for that stage, and what is missing.
   - If there is no `.build/` folder, the project has not been set up. Go to **Kickoff**.
2. Tell the owner, in two lines: the current stage and what is missing.
3. Read the one playbook named in the output: `SKILL/playbooks/<file>`. Read only that playbook. Follow its steps in order.
4. When the playbook's steps are done, run its gate command. Show the output. If the gate passes, ask the owner to go through the document's review checklist, then stop and report. Do not start the next stage in the same turn unless the owner says to.

## The seven stages

| # | Stage | Produces | Playbook | Gate passes when |
|---|---|---|---|---|
| 1 | frame | `PRD.md` | `1-frame.md` | `check_docs.py frame` finds nothing missing |
| 2 | contract | `CONTRACT.md` | `2-contract.md` | `check_docs.py contract` |
| 3 | architect | `ARCHITECTURE.md`, `build.config.json`, `CLAUDE.md` | `3-architect.md` | `check_docs.py architect` |
| 4 | slice | `BUILD_SEQUENCE.md` | `4-slice.md` | `check_docs.py slice` |
| 5 | build | code and tests, one unit at a time | `5-build.md` | every unit is `verified` |
| 6 | harden | `RELEASE.md` items H and P | `6-harden.md` | `check_docs.py harden` |
| 7 | ship | `RELEASE.md` items S | `7-ship.md` | `check_docs.py ship` |

A small project has three: brief, build, finish (`small.md`). After the last gate: `after-launch.md`.

## Rules that hold in every stage

Each rule has a reason. When a case is not covered, follow the reason.

1. **A gate stops the work.** Before the first action of a stage, run `python3 .build/status.py --require <stage>`. If it prints `BLOCKED`, stop and say which gate is open. The plugin's hook also refuses any code edit while a gate before build is open. Reason: later stages build on earlier ones, and a gap found late costs many times more to fix.
2. **Only the owner waives.** If the owner chooses to skip a gate, say what that gate protects against, then give them this command to run in their own terminal: `python3 .build/status.py --waive <gate> --reason "<their reason>"`. You cannot run it for them: the hook blocks it. Reason: a waiver is a decision about risk, and the risk is theirs.
3. **Evidence, not claims.** Say that something works only after running its check in this session, and show the real output. Say plainly what was not checked. Reason: the owner cannot yet catch a false "done", and several real AI-built products failed exactly here.
4. **One unit at a time, then stop.** After each build unit, stop and report. Commit only when the owner says so; one unit is one commit. The hook runs the checks before every commit of code and refuses it while they fail, on any branch. Work that is not finished stays in the working folder, uncommitted. Reason: a small change can be read, understood and undone.
5. **The stack comes from the requirements.** Choose language, framework and platform in the architect stage, from what the PRD and contract require. When two options both fit, take the more proven one. This skill names no stack; every command lives in `build.config.json`. Reason: the right tools for a 3D scene, a backend and a command-line tool are different.
6. **Show principles in this project's language.** The playbooks state each principle in neutral words. When you apply or explain one, show it in the code of this project. Reason: a principle is remembered from a real example.
7. **Development credentials only.** A build session never holds a production key, password or database address. Production changes only through the release pipeline and approved migrations. As soon as production exists, list a string that identifies it (its host name, its project id) under `production_markers` in `build.config.json`: the hook then refuses any command or environment file that contains one. Reason: an agent with production access has deleted a live database before; an instruction not to is not a safeguard.
8. **When a check fails twice, change method.** If `/verify-unit` fails twice in a row for the same check, stop fixing and read `SKILL/playbooks/debugging.md`. Reason: a third guess is usually a third wrong fix on top of two others.
9. **Stay inside the unit.** Change only the unit's files in scope. If something outside is needed, stop and tell the owner: the plan is wrong, not the scope check.
10. **Smallest thing that works.** Build nothing the current unit does not need.
11. **The owner approves each document, and the check settings stay as approved.** A document gate (frame, contract, architect, slice, or brief) passes only after the owner replies with its line, for example `APPROVE BRIEF`; the plugin records it from their own message. From then on the check settings in `build.config.json` are locked: you may add a production marker, but you may not change or switch off a command, remove a marker, or add a scan or scope exception. If a setting has to change, show the owner the exact change and why, and give them this command for their own terminal: `python3 .build/status.py --approve-settings --reason "<their reason>"`. A test marked as skipped or as expected to fail counts as a failing test. Reason: a guard that the guarded session can rewrite is not a guard, and a brief the owner never read is a guess.

**When the hook blocks a call,** the message says why. Do the thing it names (finish the stage, fix the failing check, ask the owner). Never reach the same result another way, for example by writing the file from a shell command. Reason: the block is the owner's safeguard, and a way around it removes the one thing they can rely on without reading the code.

If a file named "Dojo rules" is in your context, its teaching steps apply as well as these rules: the owner states, predicts and explains at the points it names, and no step introduces more than two new concepts.

## Kickoff (no `.build/` folder yet)

1. Ask the owner what they want to build, in one or two sentences, if they have not said.
2. Ask the size, and recommend one:
   - **small**: a script, a tool, one feature. No other people's data, no login, at most about five units. One document, `BRIEF.md`.
   - **full**: anything with real users, stored data about people, login or payments. Seven stages.
3. Agree a name (lowercase, hyphens) and a folder.
4. Run `python3 SKILL/scripts/scaffold.py <folder> --name <name> --size <small|full>`. Show its output. It creates the folder, a Git repository, the document templates, `build.config.json`, the check scripts in `.build/` and the `/verify-unit` command, then makes the first commit. It never overwrites a document.
   - For a project whose documents come from elsewhere (a course, an existing repository), add `--skip` with the documents to leave out, and review the existing ones against the template's checklist instead.
5. Run `python3 .build/status.py` in the new folder and start the first stage.

To move an existing project onto this skill, run the same scaffold command in its folder. To refresh a project's scripts after this skill changes, run it with `--update`.

## What is in this skill

| Path | What it is | Read it when |
|---|---|---|
| `playbooks/1-frame.md` … `7-ship.md` | Steps, principles and the gate for one stage | `status.py` names that stage |
| `playbooks/small.md` | The three-stage path for a small project | The project's size is small |
| `playbooks/debugging.md` | How to find the cause of a failure | A check fails twice |
| `playbooks/after-launch.md` | What to keep doing once people use it | Every gate is passed |
| `reference/config.md` | Every field of `build.config.json`, with examples | Setting or changing the project's commands |
| `scripts/scaffold.py` | Sets up or updates a project | Kickoff |
| `templates/` | The document templates and the files copied into `.claude/` | Reviewing a document that came from elsewhere |
| `templates/optional/` | A starting pipeline file | Unit 1 |
| `hooks/guard.py` | The hook that enforces the gates, the commit check, waivers and production values | A call is blocked and you need to know why |
| `agents/` | The two reviewer agents: `building-software:contract-reviewer` and `building-software:breaker` | Milestones and the harden stage |
| `tests/trials/` | Headless trial runs of the whole skill, with a scripted owner | After changing a playbook, a rule or the hook |
| `tests/run_tests.py` | Plants defects and checks the scripts catch them | After changing a script or template |

Inside a project, the scripts are `python3 .build/status.py`, `python3 .build/check_docs.py [gate]` and `python3 .build/verify.py`, and the command is `/verify-unit`.

## Companion skills

Matt Pocock's skills (https://github.com/mattpocock/skills) go deeper on single steps. They are optional. A playbook names one where it fits: if it is in this session's skill list (as `mattpocock-skills:<name>`, or as `<name>` alone), load it with the Skill tool at that step; if it is not, follow the playbook's own steps.

| Where | Skill | Used for |
|---|---|---|
| Frame, contract, architect | `grilling` | The interview |
| Architect | `research`, `codebase-design`, `prototype` | Library facts, module boundaries, a throwaway answer to a design question |
| Build steps 3 to 6 | `tdd` | The test-first loop |
| Debugging | `diagnosing-bugs` | Finding the cause |
| Harden | `code-review` | A third review |
| Ship | `wizard` | A script for steps only the owner can do |

A companion skill changes how a step is done. It never opens a gate, replaces a "Done when", moves the plan out of the project's documents, or changes what `/verify-unit` checks. Do not use skills that keep the plan in an issue tracker (`to-spec`, `to-tickets`, `triage`, `wayfinder`): the documents are the plan.

## Writing the documents

Each document is written by interview: ask the owner one question at a time, recommend an answer, and write the section only when you are about 95% sure what it should say. Use the exact names from earlier documents. Delete each template guidance comment as you fill its section; the gate stays open while one remains. Define each technical term in one sentence the first time it appears in a session.
