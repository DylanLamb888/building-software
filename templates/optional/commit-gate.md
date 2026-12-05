# Commit gate (optional, off by default)

A hook is a command Claude Code runs by itself at a fixed moment. This one runs
before every shell command, and when the command is `git commit` it runs
`.build/verify.py` first. If the checks fail, the commit is refused.

Without the hook, the rule "do not commit while verify fails" is only an
instruction, and an instruction can be forgotten in a long session. With the
hook, the harness enforces it.

## Turn it on for one project

1. Copy `commit_gate.py` from this folder into the project's `.build/` folder.
2. Add this to the project's `.claude/settings.json` (create the file if it
   does not exist; merge with what is there if it does):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "python3 .build/commit_gate.py" }
        ]
      }
    ]
  }
}
```

3. Start a new session in the project. Test it once: break a test on purpose,
   ask for a commit, and check that the commit is refused.

## Turn it off

Remove the `PreToolUse` entry from `.claude/settings.json`.

## Limits

- It only sees commits that Claude makes. A commit typed in a terminal is not checked; the pipeline covers that.
- It runs the full checks, so a commit takes as long as the test suite.
- It has not been tested by the skill's own test suite. Do step 3.
