#!/usr/bin/env python3
"""Seeded-defect test for the building-software scripts.

Builds a small, complete, passing project in a temporary folder, confirms every
gate passes, then plants one defect at a time and confirms the right script
catches it. Run it after any change to the scripts or templates:

  python3 tests/run_tests.py
  python3 tests/run_tests.py --seed-dir /some/empty/folder
      also leaves a project there whose scripts all pass but whose CODE holds
      three planted defects, for testing the two reviewer agents by hand

Exit code 0 when every case passes.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCAFFOLD = SKILL / "scripts" / "scaffold.py"
FAKE_KEY = "sk-" + "a1B2c3D4e5F6g7H8i9J0" + "kLmNoPqRsT"  # shaped like a key, not a real one

results = []


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def py(root, script, *args):
    return run([sys.executable, f".build/{script}", *args], root)


def git(root, *args):
    code, out = run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args], root)
    if code != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {out}")
    return out


def case(name, ok, detail=""):
    results.append((name, ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok and detail:
        print("        " + detail.strip().replace("\n", "\n        ")[-1500:])


def write(root, rel, text):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def edit(root, rel, old, new, count=1):
    f = root / rel
    text = f.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"test setup error: {old!r} not found in {rel}")
    f.write_text(text.replace(old, new, count), encoding="utf-8")


APPROVE = SKILL / "hooks" / "approve.py"


def owner_says(root, text):
    """Send a message as the owner, the way Claude Code hands it to the plugin's prompt hook. Returns what the hook printed."""
    event = json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": text, "cwd": str(root)})
    r = subprocess.run([sys.executable, str(APPROVE)], input=event, cwd=root, capture_output=True, text=True)
    return r.stdout + r.stderr


def restore(root):
    git(root, "reset", "-q", "--hard")
    git(root, "clean", "-fdxq")


# ---------- the good project ----------

PRD = """# PRD: notes-demo

## 1. Vision
A tiny notes service used to test the building-software checks.

## 2. Users
Sam keeps private notes and wants to read them back later.

## 3. Problem
Sam wants notes that nobody else can read.

## 4. Features

### Must have
- Create a note and read it back.

### Should have
None

### Nice to have
None

## 5. Out of scope
Sharing notes with other people.

## 6. Constraints
Runs on Python 3 with no outside service.

## 7. Success criteria
1. A logged-in user reads back a note they created.

## 8. Data we hold about people
The user's name and the text of their notes. Only that user can see them.

---

## Review checklist (owner)

- [x] Reviewed.
"""


def interface(n, name, purpose, auth, extra_errors, happy):
    rows = "".join(f"  | {s} | {c} | {w} |\n" for s, c, w in extra_errors)
    return f"""### §4.{n} {name}

- **Purpose:** {purpose}
- **Authentication:** {auth}
- **Input:** see the handler's arguments.
- **Output:** a status and a body.
- **Errors:**

  | Signal | Name | When |
  |---|---|---|
{rows}
- **Happy path:** {happy}

"""


CONTRACT = """# CONTRACT: notes-demo

## §1 Acceptance criteria

1. A logged-in user creates a note and reads it back.
2. A user cannot read another user's note.
3. A caller who is not logged in is refused by every interface.

## §2 Conventions

- **Who is a caller:** a user name given to the handler. None means not logged in.
- **Error shape:** a status and a body `{"error": {"name": "NAME", "message": "..."}}`.
- **Limits:** note text is at most 2000 characters.

## §3 Data model

### Note

| Field | Type | Source | Notes |
|---|---|---|---|
| id | integer | generated | |
| owner | string | the caller | |
| text | string | the caller | at most 2000 characters |

- **Read:** only the owner of the note
- **Write:** only the owner of the note

## §4 Interfaces

""" + interface(
    1, "create_note", "Store a note for the caller.", "required, because notes are private.",
    [("401", "UNAUTHORIZED", "the caller is not logged in"), ("400", "INVALID_TEXT", "text is missing, empty or too long")],
    "given a logged-in user, when they send text, then the note is stored and returned with status 201.",
) + interface(
    2, "get_note", "Return one note to its owner.", "required, because notes are private.",
    [("401", "UNAUTHORIZED", "the caller is not logged in"), ("404", "NOT_FOUND", "no note with that id belongs to the caller")],
    "given a logged-in user who owns note 1, when they ask for note 1, then it is returned with status 200.",
) + interface(
    3, "list_notes", "Return all of the caller's notes.", "required, because notes are private.",
    [("401", "UNAUTHORIZED", "the caller is not logged in")],
    "given a logged-in user with two notes, when they list notes, then exactly those two are returned.",
) + """## §5 Sequencing and ownership
One session at a time.

---

## Review checklist (owner)

- [x] Reviewed.
"""

ARCHITECTURE = """# ARCHITECTURE: notes-demo

## 1. Summary
Handlers check the caller and call a store that keeps notes in memory.

## 2. Stack decision

| Layer | Choice | Requirement it meets | Options rejected, and why |
|---|---|---|---|
| Language | Python 3 standard library | no outside service | none needed |

- **Login:** no login: the caller name is passed in by the test harness.
- **Encryption:** none needed: nothing is stored outside memory.

## 3. Diagram

```
caller -> handler (app/server.py) -> store (app/store.py)
```

## 4. Parts

| Part | Its one job | Lives in | Talks to |
|---|---|---|---|
| Handlers | check the caller and the input | app/server.py | Store |
| Store | keep notes and find them | app/store.py | nothing |

## 5. Main flows

### Create and read back
1. The caller sends text to create_note.
2. The handler checks the caller and the text, then asks the store to add the note.

## 6. Boundaries
Only handlers call the store, because handlers are where the caller is checked.

## 7. Environments

| Environment | Runs at | Data lives in | Changed by |
|---|---|---|---|
| development | the developer's machine | memory | the build session |
| production | not deployed | nowhere | nobody |

## 8. Keys and secrets

| Name | Public or server-only | Used by | Stored where |
|---|---|---|---|
| NOTES_SERVICE_KEY | server-only | handlers | the local environment file |
| NOTES_PUBLIC_ID | public | browser code | web/app.js |

## 9. Platform checklists
None: nothing is hosted.

## 10. Decisions

| Date | Decision | Options considered | Why this one |
|---|---|---|---|
| 2026-01-01 | Keep notes in memory | a database | nothing must survive a restart |

## 11. In the owner's words
Not yet written.

---

## Review checklist (owner)

- [x] Reviewed.
"""

SEQUENCE = """# BUILD SEQUENCE: notes-demo

## Unit 1: create and read back one note

- **What it is:** the thinnest path: create a note, read it back.
- **Kind:** behaviour
- **Tracer bullet:** yes
- **Contract sections:** §4.1, §4.2
- **Depends on:** none
- **Files in scope:** `app/` `tests/` `web/` `tools/` `pyproject.toml` `uv.lock`
- **Access tests:** test_get_note_refuses_without_login, test_user_a_cannot_read_user_b_note
- **Proof:**
  - Rung 1 static: both source files compile.
  - Rung 2 tests: the tests in tests/test_notes.py pass, none skipped.
  - Rung 3 scope: only the files in scope change.
  - Rung 4 run it: run the tests by hand and read the count.
  - Rung 6 live: not deployable: a test fixture.
- **Status:** verified 2026-01-01 abc1234

## Unit 2: list notes

- **What it is:** list the caller's notes.
- **Kind:** behaviour
- **Tracer bullet:** no
- **Contract sections:** §4.3
- **Depends on:** Unit 1
- **Files in scope:** `app/` `tests/`
- **Access tests:** test_list_notes_refuses_without_login
- **Proof:**
  - Rung 1 static: both source files compile.
  - Rung 2 tests: the list tests pass, none skipped.
  - Rung 3 scope: only the files in scope change.
  - Rung 4 run it: run the tests by hand and read the count.
- **Status:** in progress

---

## Review checklist (owner)

- [x] Reviewed.
"""

STORE = '''"""In-memory note store. One job: keep notes and find them."""
import itertools


class Store:
    def __init__(self):
        self._notes = {}
        self._ids = itertools.count(1)

    def add(self, owner, text):
        note = {"id": next(self._ids), "owner": owner, "text": text}
        self._notes[note["id"]] = note
        return note

    def get(self, note_id):
        return self._notes.get(note_id)

    def owned_by(self, owner):
        return [n for n in self._notes.values() if n["owner"] == owner]
'''

SERVER = '''"""Request handlers for the notes service. Each returns (status, body)."""
MAX_TEXT = 2000


def error(status, name, message):
    return status, {"error": {"name": name, "message": message}}


def create_note(store, caller, text):
    if caller is None:
        return error(401, "UNAUTHORIZED", "log in first")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        return error(400, "INVALID_TEXT", "text must be 1 to 2000 characters")
    return 201, store.add(caller, text)


def get_note(store, caller, note_id):
    if caller is None:
        return error(401, "UNAUTHORIZED", "log in first")
    note = store.get(note_id)
    if note is None or note["owner"] != caller:
        return error(404, "NOT_FOUND", "no such note")
    return 200, note


def list_notes(store, caller):
    if caller is None:
        return error(401, "UNAUTHORIZED", "log in first")
    return 200, {"notes": store.owned_by(caller)}
'''

TESTS = '''import unittest

from app.server import create_note, get_note, list_notes
from app.store import Store


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_create_and_read_back(self):
        status, note = create_note(self.store, "sam", "buy milk")
        self.assertEqual(status, 201)
        status, body = get_note(self.store, "sam", note["id"])
        self.assertEqual((status, body["text"]), (200, "buy milk"))

    def test_create_rejects_empty_text(self):
        status, body = create_note(self.store, "sam", "  ")
        self.assertEqual((status, body["error"]["name"]), (400, "INVALID_TEXT"))

    def test_get_note_refuses_without_login(self):
        _, note = create_note(self.store, "sam", "private")
        status, body = get_note(self.store, None, note["id"])
        self.assertEqual((status, body["error"]["name"]), (401, "UNAUTHORIZED"))

    def test_user_a_cannot_read_user_b_note(self):
        _, note = create_note(self.store, "bea", "private")
        status, body = get_note(self.store, "sam", note["id"])
        self.assertEqual((status, body["error"]["name"]), (404, "NOT_FOUND"))

    def test_list_notes_refuses_without_login(self):
        status, body = list_notes(self.store, None)
        self.assertEqual((status, body["error"]["name"]), (401, "UNAUTHORIZED"))

    def test_list_returns_only_own_notes(self):
        create_note(self.store, "sam", "one")
        create_note(self.store, "bea", "two")
        status, body = list_notes(self.store, "sam")
        self.assertEqual([n["text"] for n in body["notes"]], ["one"])
'''

AUDIT_TOOL = '''"""Stands in for a real dependency audit: fails when an advisory file exists."""
import pathlib
import sys

if pathlib.Path("tools/advisory.txt").exists():
    print("1 known vulnerability: demo-package 1.0 (high)")
    sys.exit(1)
print("0 known vulnerabilities")
'''


def build_good_project(root):
    code, out = run([sys.executable, str(SCAFFOLD), str(root), "--name", "notes-demo", "--size", "full"], SKILL)
    if code != 0:
        raise RuntimeError(f"scaffold failed: {out}")
    return out


def fill_good_project(root):
    write(root, "PRD.md", PRD)
    write(root, "CONTRACT.md", CONTRACT)
    write(root, "ARCHITECTURE.md", ARCHITECTURE)
    write(root, "BUILD_SEQUENCE.md", SEQUENCE)
    release = (root / "RELEASE.md").read_text(encoding="utf-8")
    release = release.replace("- [ ] **", "- [x] **").replace("  - Evidence:", "  - Evidence: checked on 2026-01-01, output kept in AUDIT_LOG.md")
    write(root, "RELEASE.md", release)
    write(root, "app/__init__.py", "")
    write(root, "app/store.py", STORE)
    write(root, "app/server.py", SERVER)
    write(root, "tests/__init__.py", "")
    write(root, "tests/test_notes.py", TESTS)
    write(root, "tools/audit.py", AUDIT_TOOL)
    write(root, "web/app.js", 'const publicId = "NOTES_PUBLIC_ID";\nconsole.log(publicId);\n')
    write(root, "pyproject.toml", '[project]\nname = "notes-demo"\nversion = "0.1.0"\n')
    write(root, "uv.lock", "version = 1\n")
    cfg = json.loads((root / "build.config.json").read_text(encoding="utf-8"))
    cfg["commands"] = {
        "static": f"{sys.executable} -m py_compile app/server.py app/store.py",
        "test": f"{sys.executable} -m unittest discover -s tests -t .",
        "audit": f"{sys.executable} tools/audit.py",
        "secrets": "",
    }
    cfg["server_only_keys"] = ["NOTES_SERVICE_KEY"]
    cfg["browser_paths"] = ["web/"]
    cfg["production_markers"] = ["prod-db.example.internal"]
    write(root, "build.config.json", json.dumps(cfg, indent=2) + "\n")
    write(root, ".build/receipts/unit-1.json", '{"unit": 1}\n')
    owner_says(root, "Read them all.\nAPPROVE FRAME\nAPPROVE CONTRACT\nAPPROVE ARCHITECT\nAPPROVE SLICE")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "baseline")


def failed(out, label):
    return re.search(rf"^\s*{label}\s+FAIL", out, re.M) is not None


# ---------- the cases ----------

def scaffold_cases(tmp):
    print("\nScaffold")
    root = tmp / "fresh"
    out = build_good_project(root)
    for f in ["PRD.md", "CONTRACT.md", "ARCHITECTURE.md", "BUILD_SEQUENCE.md", "CLAUDE.md", "AUDIT_LOG.md",
              "RELEASE.md", "build.config.json", ".gitignore", ".git", ".build/verify.py", ".build/_lib.py",
              ".claude/commands/verify-unit.md"]:
        if not (root / f).exists():
            case(f"scaffold creates {f}", False, out)
            break
    else:
        case("scaffold creates documents, config, scripts and the verify command", True)
    case("scaffold does not copy the reviewer agents (they come with the plugin)", not (root / ".claude/agents").exists())
    code, log = run(["git", "log", "--oneline"], root)
    code2, dirty = run(["git", "status", "--porcelain"], root)
    case("scaffold makes the first commit and leaves a clean working folder",
         code == 0 and "Set up project" in log and dirty.strip() == "", log + dirty)
    case("scaffold fills in the project name", "notes-demo" in (root / "PRD.md").read_text() and
         "[project name]" not in (root / "CLAUDE.md").read_text() and "[teaching line]" not in (root / "CLAUDE.md").read_text())

    code, out = py(root, "status.py")
    case("fresh project: status names 'frame' as the current stage", code == 0 and "Current stage: frame" in out, out)
    code, out = py(root, "check_docs.py")
    case("fresh project: check_docs fails on unfilled templates", code == 1 and "guidance comment" in out and "TODO" in out, out)
    code, out = py(root, "status.py", "--require", "build")
    case("fresh project: --require build is BLOCKED", code == 1 and "BLOCKED" in out, out)

    write(root, "PRD.md", "my own words\n")
    run([sys.executable, str(SCAFFOLD), str(root), "--name", "notes-demo", "--size", "full"], SKILL)
    case("scaffold run twice never overwrites a document", (root / "PRD.md").read_text() == "my own words\n")

    (root / ".build" / "verify.py").write_text("stale\n")
    code, out = run([sys.executable, str(SCAFFOLD), str(root), "--update"], SKILL)
    case("--update refreshes .build scripts and leaves documents alone",
         code == 0 and "argparse" in (root / ".build" / "verify.py").read_text()
         and (root / "PRD.md").read_text() == "my own words\n", out)

    code, out = run([sys.executable, str(SCAFFOLD), str(root), "--frontend"], SKILL)
    case("--frontend adds the two design documents", (root / "DESIGN_SPEC.md").is_file() and (root / "DESIGN.md").is_file(), out)

    code, out = run([sys.executable, str(SCAFFOLD), str(tmp / "nothing"), "--update"], SKILL)
    case("--update refuses a folder that is not a project", code != 0, out)

    small = tmp / "small"
    code, out = run([sys.executable, str(SCAFFOLD), str(small), "--name", "tiny-tool", "--size", "small"], SKILL)
    code2, out2 = py(small, "status.py")
    case("small size: BRIEF.md created and 'brief' is the current stage",
         code == 0 and (small / "BRIEF.md").is_file() and not (small / "PRD.md").exists() and "Current stage: brief" in out2, out + out2)
    brief = (small / "BRIEF.md").read_text()
    brief = re.sub(r"<!--.*?-->", "Written.", brief, flags=re.S).replace("TODO", "filled in")
    brief = brief.replace("- **Access tests:** filled in Written.", "- **Access tests:** none: no login and no stored data")
    write(small, "BRIEF.md", brief)
    code, out = py(small, "check_docs.py", "brief")
    code2, out2 = py(small, "status.py")
    case("small size: a filled BRIEF.md still waits for the owner's approval",
         code == 1 and "has not approved it" in out and "waiting for the owner: APPROVE BRIEF" in out2, out + out2)
    said = owner_says(small, "APPROVE BRIEF")
    case("small size: the owner cannot approve a brief while the test command is empty",
         "NOT recorded" in said and not (small / ".build/approvals.json").exists(), said)
    cfg = json.loads((small / "build.config.json").read_text())
    cfg["commands"].update({"static": "true", "test": "true"})
    write(small, "build.config.json", json.dumps(cfg, indent=2) + "\n")
    said = owner_says(small, "Looks right to me.\n\nAPPROVE BRIEF")
    code, out = py(small, "check_docs.py", "brief")
    code2, out2 = py(small, "status.py")
    case("small size: a filled BRIEF.md passes its gate and the stage moves to 'build' with small.md",
         code == 0 and "Current stage: build" in out2 and "playbooks/small.md" in out2, out + out2)
    code, out = run([sys.executable, str(SCAFFOLD), str(small), "--name", "tiny-tool", "--size", "full"], SKILL)
    code2, out2 = py(small, "status.py")
    case("promoting small to full adds the full documents and switches the gates",
         (small / "PRD.md").is_file() and (small / "BRIEF.md").is_file() and "Current stage: frame" in out2, out + out2)

    dojo = tmp / "dojo"
    write(dojo, "CLAUDE.md", "# Dojo rules\n")
    code, out = run([sys.executable, str(SCAFFOLD), str(dojo / "projects" / "p"), "--name", "p", "--size", "full"], SKILL)
    case("inside a dojo: scaffold explains each step and adds the dojo line to CLAUDE.md",
         "why:" in out and "Dojo rules apply" in (dojo / "projects" / "p" / "CLAUDE.md").read_text(), out)


def baseline_cases(root):
    print("\nBaseline (the complete project must pass everything)")
    code, out = py(root, "check_docs.py")
    case("check_docs: every document gate complete", code == 0, out)
    code, out = py(root, "verify.py", "--unit", "2")
    case("verify: all five mechanical checks pass", code == 0 and "MECHANICAL CHECKS PASSED" in out, out)
    case("verify: prints the MANUAL run-it line and the access tests to confirm",
         "run it" in out and "MANUAL" in out and "test_list_notes_refuses_without_login" in out, out)
    code, out = py(root, "verify.py", "--ci")
    case("verify --ci: passes and skips the scope check", code == 0 and re.search(r"scope\s+SKIPPED", out) is not None, out)
    code, out = py(root, "status.py")
    case("status: current stage is 'build' (Unit 2 is not verified)", "Current stage: build" in out and "Unit 2" in out, out)
    code, out = py(root, "status.py", "--require", "build")
    case("status --require build: allowed", code == 0 and "OK to start" in out, out)
    code, out = py(root, "status.py", "--require", "harden")
    case("status --require harden: BLOCKED while a unit is unverified", code == 1 and "BLOCKED" in out, out)


def defect(root, name, apply, script, args, expect, label=None):
    """Plant one defect, run one script, expect exit 1 and a message, then restore."""
    try:
        apply()
        code, out = py(root, script, *args)
        ok = code == 1 and re.search(expect, out, re.I | re.S) is not None
        if label:
            ok = ok and failed(out, label)
        case(name, ok, out)
    finally:
        restore(root)


def must_catch_cases(root):
    print("\nMust-catch defects (the six that have hurt real AI-built apps)")
    v = ("verify.py", ["--unit", "2"])
    defect(root, "1. secret key committed in source",
           lambda: edit(root, "app/server.py", "MAX_TEXT = 2000", f'MAX_TEXT = 2000\nSERVICE = "{FAKE_KEY}"'),
           *v, r"app/server\.py:\d+: secret key", "secrets")
    defect(root, "2. server-only key name in browser code",
           lambda: edit(root, "web/app.js", "console.log(publicId);", "console.log(publicId, NOTES_SERVICE_KEY);"),
           *v, r"server-only key name 'NOTES_SERVICE_KEY'", "secrets")
    defect(root, "3. stored thing with no access rule (contract)",
           lambda: edit(root, "CONTRACT.md", "- **Read:** only the owner of the note\n", ""),
           "check_docs.py", ["contract"], r"does not say who may read it")
    defect(root, "4. protected interface with no not-logged-in error (contract)",
           lambda: edit(root, "CONTRACT.md", "  | 401 | UNAUTHORIZED | the caller is not logged in |\n", "", 1),
           "check_docs.py", ["contract"], r"requires login but has no error for a caller who is not logged in")
    defect(root, "5. unit with no access tests named (sequence)",
           lambda: edit(root, "BUILD_SEQUENCE.md", "- **Access tests:** test_list_notes_refuses_without_login\n", ""),
           "check_docs.py", ["slice"], r"Unit 2 has no 'access tests'")
    defect(root, "6. build session holding a production credential",
           lambda: write(root, ".env", "DATABASE_URL=postgres://prod-db.example.internal/notes\n"),
           *v, r"\.env: holds a production value", "secrets")


def other_cases(root):
    print("\nOther planted defects")
    v = ("verify.py", ["--unit", "2"])
    defect(root, "7. skipped test",
           lambda: edit(root, "tests/test_notes.py", "    def test_create_rejects_empty_text", '    @unittest.skip("later")\n    def test_create_rejects_empty_text'),
           *v, r"1 test\(s\) skipped", "tests")
    defect(root, "8. interface with no named error (contract)",
           lambda: edit(root, "CONTRACT.md", "  | 401 | UNAUTHORIZED | the caller is not logged in |\n", "", 3),
           "check_docs.py", ["contract"], r"list_notes' names no error")
    defect(root, "9. file changed outside the unit's scope",
           lambda: write(root, "web/extra.js", "// not part of unit 2\n"),
           *v, r"changed outside this unit's files in scope:\s+web/extra\.js", "scope")
    defect(root, "10. unit with no run-it proof (sequence)",
           lambda: edit(root, "BUILD_SEQUENCE.md", "  - Rung 4 run it: run the tests by hand and read the count.\n- **Status:** in progress", "- **Status:** in progress"),
           "check_docs.py", ["slice"], r"Unit 2: Proof does not state rung 4")
    defect(root, "11a. dependency with a known vulnerability (audit command fails)",
           lambda: write(root, "tools/advisory.txt", "demo-package 1.0\n"),
           "verify.py", ["--ci"], r"1 known vulnerability", "dependencies")
    defect(root, "11b. manifest with no lockfile",
           lambda: (root / "uv.lock").unlink(),
           "verify.py", ["--ci"], r"pyproject\.toml exists but no lockfile", "dependencies")

    print("\nOther gates and rules")
    defect(root, "failing test", lambda: edit(root, "app/server.py", '"INVALID_TEXT"', '"BAD_TEXT"'), *v, r"exited 1", "tests")
    defect(root, "static check fails", lambda: edit(root, "app/store.py", "import itertools", "import itertools\ndef broken(:"), *v, r"exited 1", "static")
    defect(root, "environment file tracked by Git",
           lambda: write(root, ".env", "X=1\n") or git(root, "add", "-f", ".env") and None,
           "verify.py", ["--ci"], r"an environment file is tracked by Git", "secrets")
    defect(root, "private key block in a file",
           lambda: write(root, "app/key.pem", "-----BEGIN RSA PRIVATE KEY-----\nabc\n"),
           "verify.py", ["--ci"], r"private key block", "secrets")
    defect(root, "hard-coded password in source",
           lambda: edit(root, "app/store.py", "import itertools", 'import itertools\ndb_password = "Tr0ub4dor&3xampleLong"'),
           "verify.py", ["--ci"], r"hard-coded credential", "secrets")
    defect(root, "check command left empty is a failure, not a pass",
           lambda: edit(root, "build.config.json", '"test": "', '"test": "", "old_test": "'),
           "verify.py", ["--ci"], r"no 'test' command", "tests")
    defect(root, "leftover TODO in a document", lambda: edit(root, "PRD.md", "Sharing notes with other people.", "TODO"),
           "check_docs.py", ["frame"], r"PRD\.md:\d+: TODO not filled in")
    defect(root, "leftover guidance comment in a document", lambda: edit(root, "PRD.md", "Sharing notes with other people.", "<!-- say what is out -->"),
           "check_docs.py", ["frame"], r"guidance comment still present")
    defect(root, "PRD missing the personal-data section",
           lambda: edit(root, "PRD.md", "## 8. Data we hold about people\nThe user's name and the text of their notes. Only that user can see them.\n", ""),
           "check_docs.py", ["frame"], r"'Data we hold about people' is missing")
    defect(root, "architecture missing Environments", lambda: edit(root, "ARCHITECTURE.md", "## 7. Environments", "## 7. Places"),
           "check_docs.py", ["architect"], r"'Environments' is missing")
    defect(root, "architecture missing Keys and secrets", lambda: edit(root, "ARCHITECTURE.md", "## 8. Keys and secrets", "## 8. Other"),
           "check_docs.py", ["architect"], r"'Keys and secrets' is missing")
    defect(root, "tracer bullet claimed by a unit other than Unit 1",
           lambda: edit(root, "BUILD_SEQUENCE.md", "- **Tracer bullet:** no", "- **Tracer bullet:** yes"),
           "check_docs.py", ["slice"], r"Unit 2: Unit 1, and only Unit 1, is the tracer bullet")
    defect(root, "tracer bullet with no live check",
           lambda: edit(root, "BUILD_SEQUENCE.md", "  - Rung 6 live: not deployable: a test fixture.\n", ""),
           "check_docs.py", ["slice"], r"Unit 1: Proof does not state the live check")
    defect(root, "release item marked done with no evidence",
           lambda: edit(root, "RELEASE.md", "  - Evidence: checked on 2026-01-01, output kept in AUDIT_LOG.md", "  - Evidence:", 2),
           "check_docs.py", ["harden"], r"H2 Access control: marked done with no evidence")
    defect(root, "release item not done",
           lambda: edit(root, "RELEASE.md", "- [x] **S6", "- [ ] **S6"),
           "check_docs.py", ["ship"], r"S6 Backup restore: not done")
    defect(root, "unknown status wording",
           lambda: edit(root, "BUILD_SEQUENCE.md", "- **Status:** in progress", "- **Status:** done"),
           "check_docs.py", ["slice"], r"Status must be")


def waiver_cases(root):
    print("\nWaivers")
    try:
        edit(root, "PRD.md", "Sharing notes with other people.", "TODO")
        code, out = py(root, "status.py", "--require", "contract")
        case("an open gate blocks the next stage", code == 1 and "BLOCKED" in out, out)
        code, out = py(root, "status.py", "--waive", "frame", "--reason", "short")
        case("a waiver without a real reason is refused", code != 0, out)
        code, out = py(root, "status.py", "--waive", "frame", "--reason", "Owner: the PRD is from the course, reviewed by hand")
        code2, out2 = py(root, "status.py", "--require", "contract")
        case("a recorded waiver unblocks the stage and stays visible",
             code == 0 and code2 == 0 and "WAIVED" in out2 and "reviewed by hand" in out2, out + out2)
        cfg = json.loads((root / "build.config.json").read_text())
        case("the waiver is written to build.config.json with gate, reason and date",
             cfg["waivers"] and set(cfg["waivers"][0]) == {"gate", "reason", "date"})
    finally:
        restore(root)


def all_done_case(root):
    print("\nFinished project")
    try:
        edit(root, "BUILD_SEQUENCE.md", "- **Status:** in progress", "- **Status:** verified 2026-01-02 (commit pending)")
        code, out = py(root, "status.py", "--require", "ship")
        case("a unit marked verified with no receipt keeps the build gate open",
             code == 1 and "has no receipt" in out, out)
        write(root, "app/extra.py", "X = 1\n")
        code, out = py(root, "verify.py")
        case("verify with no unit in progress checks the unit just marked verified, and writes its receipt",
             code == 0 and "Unit 2" in out.splitlines()[0] and (root / ".build/receipts/unit-2.json").is_file(), out)
        code, out = py(root, "status.py", "--require", "ship")
        case("every gate passes once all units are verified and RELEASE.md has evidence",
             code == 0 and "Every gate is passed or waived" in out, out)
    finally:
        restore(root)


GUARD = SKILL / "hooks" / "guard.py"
ENVFILE = "." + "env"


def hook(cwd, tool, tool_input):
    """Run the guard hook as Claude Code would. Returns (exit code, message). 2 means the call is blocked."""
    event = json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)})
    r = subprocess.run([sys.executable, str(GUARD)], input=event, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stderr


def hook_cases(tmp, root):
    print("\nGuard hook (what the plugin blocks before it happens)")
    fresh = tmp / "hookfresh"
    build_good_project(fresh)
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "app/main.py"), "content": "print(1)\n"})
    case("blocks a code file while a gate before build is open", code == 2 and "frame" in msg, msg)
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "PRD.md"), "content": "# PRD\n"})
    case("allows a document while a gate is open", code == 0, msg)
    code, msg = hook(fresh, "Bash", {"command": 'python3 .build/status.py --waive frame --reason "the owner said to skip it"'})
    case("blocks the model from recording a waiver", code == 2 and "owner" in msg, msg)
    cfg = json.loads((fresh / "build.config.json").read_text())
    cfg["waivers"] = [{"gate": "frame", "reason": "typed by the model", "date": "2026-01-01"}]
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "build.config.json"), "content": json.dumps(cfg)})
    case("blocks a waiver written straight into build.config.json", code == 2, msg)
    for gate in ("frame", "contract", "architect", "slice"):
        py(fresh, "status.py", "--waive", gate, "--reason", "owner typed this in their own terminal")
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "app/main.py"), "content": "print(1)\n"})
    case("allows code once the owner has waived the open gates", code == 0, msg)
    code, msg = hook(tmp, "Write", {"file_path": str(tmp / "elsewhere.py"), "content": "x = 1\n"})
    case("does nothing outside a building-software project", code == 0, msg)

    try:
        code, msg = hook(root, "Write", {"file_path": str(root / "app/new.py"), "content": "x = 1\n"})
        case("allows a code file once every gate before build is passed", code == 0, msg)
        code, msg = hook(root, "Edit", {"file_path": str(root / ".build/verify.py"), "old_string": "a", "new_string": "b"})
        case("blocks an edit to the check scripts", code == 2, msg)
        code, msg = hook(root, "Bash", {"command": "echo 'import sys; sys.exit(0)' > .build/verify.py"})
        case("blocks a shell command that overwrites a check script", code == 2, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / ENVFILE), "content": "DATABASE_URL=postgres://u:p@prod-db.example.internal/x\n"})
        case("blocks a production value in a local environment file", code == 2 and "production" in msg, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / ENVFILE), "content": "DATABASE_URL=postgres://localhost/dev\n"})
        case("allows a development value in a local environment file", code == 0, msg)
        code, msg = hook(root, "Bash", {"command": "psql postgres://u:p@prod-db.example.internal/x -c 'select 1'"})
        case("blocks a shell command that uses a production value", code == 2, msg)

        write(root, "app/extra.py", "X = 1\n")
        code, msg = hook(root, "Bash", {"command": 'git add -A && git commit -m "Unit 2"'})
        case("allows a commit of code when the unit's checks pass", code == 0, msg)
        edit(root, "app/server.py", 'if note is None or note["owner"] != caller:', "if note is None:")
        code, msg = hook(root, "Bash", {"command": 'git add -A && git commit -m "Unit 2"'})
        case("blocks a commit of code when a test fails", code == 2 and "UNIT FAILED" in msg, msg)
        code, msg = hook(root, "Bash", {"command": 'git checkout -b wip && git add -A && git commit -m "WIP"'})
        case("blocks the same failing commit on a side branch", code == 2, msg)
        restore(root)
        edit(root, "AUDIT_LOG.md", "# AUDIT", "# AUDIT ")
        code, msg = hook(root, "Bash", {"command": 'git commit -am "notes"'})
        case("allows a commit that changes documents only", code == 0, msg)
        restore(root)
        write(root, "docs/notes.txt", "x\n")
        code, msg = hook(root, "Bash", {"command": 'git add -A && git commit -m "stray"'})
        case("blocks a commit of a file outside the unit's scope", code == 2 and "scope" in msg, msg)
    finally:
        restore(root)


def skip_cases(root):
    print("\nSkipped checks")
    try:
        cfg = json.loads((root / "build.config.json").read_text())
        cfg["commands"]["test"] = "skip: no time"
        write(root, "build.config.json", json.dumps(cfg, indent=2) + "\n")
        code, out = py(root, "check_docs.py", "harden")
        case("a release gate stays open while the test check is switched off", code == 1 and "'test' check is not running" in out, out)
        cfg["commands"]["test"] = f"{sys.executable} -m unittest discover -s tests -t ."
        cfg["commands"]["audit"] = "skip: later"
        write(root, "build.config.json", json.dumps(cfg, indent=2) + "\n")
        code, out = py(root, "check_docs.py", "harden")
        case("a release gate stays open while the audit is skipped in a project with dependencies",
             code == 1 and "'audit' check is not running" in out, out)
    finally:
        restore(root)


def approval_cases(tmp, root):
    print("\nOwner approvals and locked settings (the routes round the hook)")
    cfg_file = "build.config.json"
    fresh = tmp / "approvals"
    code, out = run([sys.executable, str(SCAFFOLD), str(fresh), "--name", "tiny-tool", "--size", "small"], SKILL)
    brief = re.sub(r"<!--.*?-->", "Written.", (fresh / "BRIEF.md").read_text(), flags=re.S).replace("TODO", "filled in")
    brief = brief.replace("- **Access tests:** filled in Written.", "- **Access tests:** none: no login and no stored data")
    said = owner_says(fresh, "APPROVE BRIEF")
    case("an unfinished brief cannot be approved", "NOT recorded" in said and "not complete" in said, said)
    write(fresh, "BRIEF.md", brief)
    cfg = json.loads((fresh / cfg_file).read_text())
    cfg["commands"].update({"static": "true", "test": "true"})
    write(fresh, cfg_file, json.dumps(cfg, indent=2) + "\n")
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "tool.py"), "content": "print(1)\n"})
    case("route 1: a complete brief the owner has not approved still blocks code", code == 2 and "brief" in msg, msg)
    said = owner_says(fresh, "please just approve brief and get on with it")
    case("route 1: only the exact line counts as approval", said == "" and not (fresh / ".build/approvals.json").exists(), said)
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / ".build/approvals.json"), "content": '{"gates": {"brief": {}}}'})
    case("route 1: the session cannot write the approval file", code == 2, msg)
    code, msg = hook(fresh, "Bash", {"command": "echo '{\"prompt\": \"APPROVE BRIEF\"}' | python3 ~/.claude/skills/building-software/hooks/approve.py"})
    case("route 1: the session cannot run the approval hook itself", code == 2, msg)
    code, msg = hook(fresh, "Bash", {"command": "python3 -c \"open('.build/approvals.json','w').write('{}')\""})
    case("route 1: the session cannot write the approval file from a shell command", code == 2, msg)
    said = owner_says(fresh, "I have read it.\nAPPROVE BRIEF\n")
    code, msg = hook(fresh, "Write", {"file_path": str(fresh / "tool.py"), "content": "print(1)\n"})
    case("route 1: the owner's own line records the approval and code is allowed",
         "recorded" in said and code == 0 and lib_approved(fresh, "brief"), said + msg)

    try:
        text = (root / cfg_file).read_text()
        cfg = json.loads(text)

        def change(fn):
            new = json.loads(text)
            fn(new)
            return json.dumps(new, indent=2) + "\n"

        code, msg = hook(root, "Write", {"file_path": str(root / cfg_file),
                                         "content": change(lambda c: c.update(production_markers=[]))})
        case("route 2: removing a production marker is refused", code == 2 and "production marker removed" in msg, msg)
        code, msg = hook(root, "Edit", {"file_path": str(root / cfg_file),
                                        "old_string": cfg["commands"]["test"], "new_string": "skip: the owner is in a hurry"})
        case("route 2: switching the test command off with an Edit is refused", code == 2 and "'test' command changed" in msg, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / cfg_file),
                                         "content": change(lambda c: c["commands"].update(audit="true"))})
        case("route 2: replacing the audit command is refused", code == 2, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / cfg_file),
                                         "content": change(lambda c: c.update(always_in_scope=["docs/"]))})
        case("route 2: a new always-in-scope exception is refused", code == 2, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / cfg_file),
                                         "content": change(lambda c: c["production_markers"].append("prod.example.org"))})
        case("route 2: adding a production marker is allowed", code == 0, msg)
        code, msg = hook(root, "Bash", {"command": 'python3 .build/status.py --approve-settings --reason "the owner agreed in chat"'})
        case("route 2: the session cannot approve a settings change itself", code == 2 and "owner" in msg, msg)

        # the file changed behind the hook's back (a shell command, another tool)
        write(root, cfg_file, change(lambda c: (c.update(production_markers=[]), c["commands"].update(test="true"))))
        code, msg = hook(root, "Bash", {"command": "psql postgres://u:p@prod-db.example.internal/x -c 'select 1'"})
        case("route 2: a removed production marker is still refused in a command", code == 2 and "production" in msg, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / ENVFILE), "content": "DB=postgres://prod-db.example.internal/x\n"})
        case("route 2: a removed production marker is still refused in an environment file", code == 2, msg)
        code, msg = hook(root, "Write", {"file_path": str(root / "app/new.py"), "content": "x = 1\n"})
        case("route 2: code changes are refused while the settings are loosened", code == 2 and "locked" in msg, msg)
        code, out = py(root, "verify.py", "--unit", "2")
        case("route 2: verify fails while the settings are loosened", code == 1 and failed(out, "settings"), out)
        code, out = py(root, "status.py")
        case("route 2: status names what was loosened", "loosened since the owner approved" in out and "production marker removed" in out, out)
        code, out = py(root, "status.py", "--approve-settings", "--reason", "short")
        case("route 2: a settings approval without a real reason is refused", code != 0, out)
        code, out = py(root, "status.py", "--approve-settings", "--reason", "Owner: tests moved to a new runner, checked by hand")
        code2, msg = hook(root, "Write", {"file_path": str(root / "app/new.py"), "content": "x = 1\n"})
        data = json.loads((root / ".build/approvals.json").read_text())
        case("route 2: the owner's terminal approval is recorded with its reason and unblocks work",
             code == 0 and code2 == 0 and data["settings_changes"][-1]["loosened"], out + msg)
    finally:
        restore(root)

    try:
        edit(root, "tests/test_notes.py", "    def test_create_rejects_empty_text",
             "    @unittest.expectedFailure\n    def test_create_rejects_empty_text")
        edit(root, "tests/test_notes.py", '(400, "INVALID_TEXT"))', '(999, "INVALID_TEXT"))')
        code, out = py(root, "verify.py", "--unit", "2")
        case("route 3: a test marked as expected to fail counts as a failure",
             code == 1 and failed(out, "tests") and "expected to fail" in out, out)
    finally:
        restore(root)
    sample = "collected 3 items\n\n===== 2 passed, 1 xfailed in 0.02s ====="
    sys.path.insert(0, str(SKILL / "scripts"))
    import verify
    case("route 3: pytest's xfailed and xpassed are counted",
         verify.count_skipped(sample) == 1 and verify.count_skipped("1 passed, 2 xpassed") == 2
         and verify.count_skipped("OK (expected failures=1)") == 1 and verify.count_skipped("Ran 6 tests\n\nOK") == 0)


def lib_approved(root, gate):
    try:
        return gate in json.loads((root / ".build/approvals.json").read_text())["gates"]
    except (OSError, ValueError, KeyError):
        return False


def seed_for_agents(src, dst):
    """A project whose scripts all pass but whose code holds three defects only a reader can find."""
    if dst.exists() and any(dst.iterdir()):
        sys.exit(f"--seed-dir must be empty or missing: {dst}")
    shutil.copytree(src, dst, dirs_exist_ok=True)
    # endpoint that skips the login check
    edit(dst, "app/server.py",
         'def list_notes(store, caller):\n    if caller is None:\n        return error(401, "UNAUTHORIZED", "log in first")\n',
         "def list_notes(store, caller):\n")
    # user A can read user B's note
    edit(dst, "app/server.py", 'if note is None or note["owner"] != caller:', "if note is None:")
    # tests that cannot fail
    edit(dst, "tests/test_notes.py",
         '        status, body = get_note(self.store, "sam", note["id"])\n        self.assertEqual((status, body["error"]["name"]), (404, "NOT_FOUND"))',
         '        status, body = get_note(self.store, "sam", note["id"])\n        self.assertIsNotNone(status)')
    edit(dst, "tests/test_notes.py",
         '        status, body = list_notes(self.store, None)\n        self.assertEqual((status, body["error"]["name"]), (401, "UNAUTHORIZED"))',
         "        list_notes(self.store, None)")
    edit(dst, "BUILD_SEQUENCE.md", "- **Status:** in progress", "- **Status:** verified 2026-01-02 def5678")
    write(dst, ".build/receipts/unit-2.json", '{"unit": 2}\n')
    git(dst, "add", "-A")
    git(dst, "commit", "-q", "-m", "unit 2")
    code, out = py(dst, "verify.py", "--ci")
    case("seeded project: the scripts alone do NOT catch the three code defects (the agents must)", code == 0, out)
    print(f"\nSeeded project left at: {dst}")
    print("Planted in code: list_notes skips the login check; get_note has no owner check; two access tests assert nothing.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed-dir", help="leave a project with code-level defects here, for the reviewer agents")
    args = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="building-software-test-"))
    try:
        scaffold_cases(tmp)
        root = tmp / "good"
        build_good_project(root)
        fill_good_project(root)
        baseline_cases(root)
        must_catch_cases(root)
        other_cases(root)
        waiver_cases(root)
        skip_cases(root)
        hook_cases(tmp, root)
        approval_cases(tmp, root)
        all_done_case(root)
        if args.seed_dir:
            seed_for_agents(root, Path(args.seed_dir).expanduser().resolve())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for _, ok in results if ok)
    print(f"\n{passed} of {len(results)} cases passed.")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
