# building-software

A Claude Code plugin that conducts a software project from idea to live users through gated stages, and enforces the gates with a hook.

It is written for people who direct Claude Code rather than write the code themselves. The stages make you say what you are building before any code exists, each unit of work has to pass its checks before it is committed, and the hook holds those rules even when you tell the session to skip them.

## Install

Needs Claude Code, Git and Python 3. Clone the repository into your personal skills folder, keeping the folder name `building-software`:

```
git clone https://github.com/DylanLamb888/building-software ~/.claude/skills/building-software
```

Start a new Claude Code session. The plugin loads by itself as `building-software@skills-dir`. To update it later, run `git pull` in that folder.

## What is in it

| Part | What it does |
|---|---|
| `SKILL.md`, `playbooks/` | The stages, their steps and their principles. Loaded as the skill `building-software`. |
| `scripts/` | `scaffold.py` sets up a project. `status.py`, `check_docs.py` and `verify.py` are copied into each project's `.build/` folder, so a pipeline can run them without the plugin. |
| `hooks/guard.py` | Runs before every Bash, Edit and Write call. Inside a project it refuses: code edits while a gate before build is open, a commit of code while the unit's checks fail, a session recording a waiver, a production value in a command or local environment file, edits to `.build/`, and loosening the check settings after the owner approved them. |
| `hooks/approve.py` | Runs on every message the owner sends. A line that says only `APPROVE BRIEF` (or `FRAME`, `CONTRACT`, `ARCHITECT`, `SLICE`) records the owner's approval of that document and locks the check settings. A session cannot send the owner's message, so it cannot approve its own document. |
| `agents/` | Two reviewers: `building-software:contract-reviewer` and `building-software:breaker`. |
| `templates/` | The project documents, the config file and a starting pipeline file. |
| `tests/run_tests.py` | Plants defects and checks the scripts and the hook catch them. No model involved. |
| `tests/trials/` | Headless runs of the whole skill with a scripted owner, scored from transcripts and Git history. |

## Works with Matt Pocock's skills

Optional. If [Matt Pocock's skills](https://github.com/mattpocock/skills) are installed, the playbooks load some of them at the step where each fits: `grilling` for the interviews, `research`, `codebase-design` and `prototype` in the architect stage, `tdd` in the build loop, `diagnosing-bugs` when a check keeps failing, `code-review` in the harden stage and `wizard` for steps only the owner can do. Without them the playbooks' own steps are used. They change how a step is done; the gates and the hook stay the same.

## Use

Start a session in an empty folder and say what you want to build. To set up a project by hand:

```
python3 ~/.claude/skills/building-software/scripts/scaffold.py <folder> --name <name> --size <small|full>
```

To waive a gate, the owner runs this in their own terminal (a session cannot):

```
python3 .build/status.py --waive <gate> --reason "<reason>"
```

## Test after any change

```
python3 tests/run_tests.py
BS_TRIALS_DIR=/some/folder tests/trials/run_all.sh
```

The first takes seconds. The second starts 15 model sessions and takes about half an hour; score each run with `python3 tests/trials/score.py <run folder>`.

## Limits

- The hook makes the rules hard to skip, not impossible. A setting can turn all hooks off, and a shell command can still write a file. The pipeline that runs `verify.py --ci` on every push is the check outside the session.
- The hook cannot judge whether release evidence is true, whether a test was written first, or whether a design is simple. Those stay with the playbooks, the reviewer agents and the owner.
- It has been tried on a small command-line project with scripted test sessions. The full path (deploy, pipeline, real users) has not been tested end to end.

## Licence

MIT. See `LICENSE`.
