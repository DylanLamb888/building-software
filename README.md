# building-software

A Claude Code plugin that conducts a software project from idea to live users through gated stages, and enforces the gates with a hook.

## What is in it

| Part | What it does |
|---|---|
| `SKILL.md`, `playbooks/` | The stages, their steps and their principles. Loaded as the skill `building-software`. |
| `scripts/` | `scaffold.py` sets up a project. `status.py`, `check_docs.py` and `verify.py` are copied into each project's `.build/` folder, so a pipeline can run them without the plugin. |
| `hooks/guard.py` | Runs before every Bash, Edit and Write call. Inside a project it refuses: code edits while a gate before build is open, a commit of code while the unit's checks fail, a session recording a waiver, a production value in a command or local environment file, and edits to `.build/`. |
| `agents/` | Two reviewers: `building-software:contract-reviewer` and `building-software:breaker`. |
| `templates/` | The project documents, the config file and a starting pipeline file. |
| `tests/run_tests.py` | Plants defects and checks the scripts and the hook catch them. No model involved. |
| `tests/trials/` | Headless runs of the whole skill with a scripted owner, scored from transcripts and Git history. |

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
