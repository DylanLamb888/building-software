# build.config.json

One file per project. It tells the check scripts how this project is checked, so the scripts need to know nothing about any language or framework. It is committed to Git. It holds no secrets.

```json
{
  "name": "my-app",
  "size": "full",
  "commands": {
    "static": "",
    "test": "",
    "audit": "",
    "secrets": ""
  },
  "server_only_keys": [],
  "browser_paths": [],
  "production_markers": [],
  "secrets_allow": [],
  "always_in_scope": [],
  "waivers": []
}
```

## Fields

| Field | What it is | Set in |
|---|---|---|
| `name` | The project's name. | Kickoff (scaffold) |
| `size` | `full` (seven gates) or `small` (three). Change it only by running scaffold with the new size. | Kickoff |
| `commands.static` | The command that checks the code is well-formed without running it: a type check, a compile, a linter. Must exit 0 on success. | Architect |
| `commands.test` | The command that runs the whole test suite. Must exit 0 only when every test passes. Its output must show skipped tests, because a skipped test counts as a failure. | Architect |
| `commands.audit` | The command that checks dependencies against known vulnerabilities. Must exit non-zero when a serious one is found. | Architect |
| `commands.secrets` | Optional. An extra secret scanner to run after the built-in scan. Leave empty to use only the built-in scan. | Any time |
| `server_only_keys` | The names (not values) of keys that must never reach a browser, from `ARCHITECTURE.md` §8. | Architect |
| `browser_paths` | Folders whose files are sent to browsers. The scan fails if a server-only key name appears in them. | Architect |
| `production_markers` | Strings that appear only in production values, such as the production database host. The scan fails if one is found in a local environment file. Use a host name or project identifier, never a secret. | Architect |
| `secrets_allow` | Strings or path fragments the secret scan should ignore, for example a documented fake key in a test fixture. Each entry needs a reason in `AUDIT_LOG.md`. | Rarely |
| `always_in_scope` | Extra files every unit may change without a scope failure. Documents, this file and lockfiles are already allowed. | Rarely |
| `waivers` | Written by `status.py --waive`, which the owner runs in their own terminal. The hook blocks any other way of changing it. | By the owner |

## Locked settings

When the owner approves a document gate (a line such as `APPROVE BRIEF` in their own message), the plugin copies `size`, the four `commands`, `production_markers`, `server_only_keys`, `browser_paths`, `secrets_allow` and `always_in_scope` into `.build/approvals.json`. After that a build session may tighten them (fill an empty command, add a marker or a server-only key) but not loosen them: changing or switching off a command, removing a marker, key or browser path, or adding a `secrets_allow` or `always_in_scope` entry is refused, and while the file is looser than the approved copy, code edits, commits and `verify.py` all fail. The owner accepts a change by running `python3 .build/status.py --approve-settings --reason "..."` in their own terminal. `.build/approvals.json` is committed to Git.

## Rules for the three required commands

- **Empty is a failure.** `verify.py` fails a check whose command is empty. This is deliberate: a check nobody configured must not look like a check that passed.
- **To skip one on purpose,** set it to `skip: ` followed by the reason, for example `"audit": "skip: no dependencies, standard library only"`. The report then shows SKIPPED with the reason. A skipped `static` or `test` check keeps the harden and finish gates open, and so does a skipped `audit` when the project has a dependency manifest. The owner should agree to each skip.
- **Each command runs from the project root** and must work on a clean checkout after the dependencies are installed, because the pipeline runs the same commands.
- **Join steps with `&&`** when a check needs more than one, for example a type check and a linter.

## Examples

These show the shape. Check each tool's current documentation before using a command; tools change.

| Stack | static | test | audit |
|---|---|---|---|
| TypeScript, Node | `npx tsc --noEmit` | `npm test` | `npm audit --audit-level=high` |
| Python with uv | `uv run ruff check . && uv run mypy .` | `uv run pytest -rs` | `uv run pip-audit` |
| Rust | `cargo check && cargo clippy -- -D warnings` | `cargo test` | `cargo audit` |
| Go | `go vet ./...` | `go test -v ./...` | `govulncheck ./...` |
| Three.js site (Vite) | `npx tsc --noEmit` | `npx vitest run` | `npm audit --audit-level=high` |
| Blender script | `python3 -m py_compile scripts/*.py` | `blender -b -P tests/run.py` | `skip: no third-party packages` |
| Shell tool | `shellcheck *.sh` | `bats tests/` | `skip: no dependencies` |

Notes:

- Use test flags that print skipped tests (`-rs` for pytest, `-v` for Go), or the skip check has nothing to read.
- For a visual project, the test command can include a render-and-compare step. Name what it compares in the unit's rung 2.

## What the built-in secret scan looks for

Private key blocks; keys in common provider formats (payment, cloud, source hosting, chat, AI services); signed tokens; and assignments such as `password = "..."` or `api_key: "..."` with a long literal value. It also fails when an environment file is tracked by Git. It reads every file Git tracks or would track, and never prints the value it found.

It is a net with holes: it cannot know a secret in a format it has never seen. The architecture's list of server-only keys, the reviewer agents and the release checks cover what it misses.
