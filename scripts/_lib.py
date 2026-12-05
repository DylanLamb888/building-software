#!/usr/bin/env python3
"""Shared helpers for the building-software scripts. Python 3 standard library only.

The scripts read a project's documents and its build.config.json. They know
nothing about any language or framework: every stack-specific command comes
from the config file.
"""
import json
import os
import re
import sys
from pathlib import Path

CONFIG = "build.config.json"
APPROVALS = ".build/approvals.json"
DOC_GATES = ("frame", "contract", "architect", "slice", "brief")  # gates that are a document the owner approves
GATE_DOC = {"frame": "PRD.md", "contract": "CONTRACT.md", "architect": "ARCHITECTURE.md",
            "slice": "BUILD_SEQUENCE.md", "brief": "BRIEF.md"}

FULL_GATES = ["frame", "contract", "architect", "slice", "build", "harden", "ship"]
SMALL_GATES = ["brief", "build", "finish"]

PLAYBOOK = {
    "frame": "1-frame.md",
    "contract": "2-contract.md",
    "architect": "3-architect.md",
    "slice": "4-slice.md",
    "build": "5-build.md",
    "harden": "6-harden.md",
    "ship": "7-ship.md",
    "brief": "small.md",
    "finish": "small.md",
}

COMMENT = re.compile(r"<!--.*?-->", re.S)
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FIELD = re.compile(r"^\s*(?:-\s*)?\*\*(.+?):\*\*\s*(.*)$")
UNIT = re.compile(r"^Unit\s+(\d+)\s*:\s*(.+)$")
ITEM = re.compile(r"^- \[( |x|X|w|W)\] \*\*([A-Z]\d+)\b\s*(.*?)\*\*")
EVIDENCE = re.compile(r"^\s+- Evidence:\s*(.*)$")
STATUS_OK = re.compile(r"^(not started|in progress|verified \d{4}-\d{2}-\d{2}.*)$")
KINDS = ("behaviour", "behavior", "visual", "spike")


# ---------- project and config ----------

def find_root(start=None):
    """Walk up from the current folder to the folder holding build.config.json."""
    p = Path(start or os.getcwd()).resolve()
    for d in [p, *p.parents]:
        if (d / CONFIG).is_file():
            return d
    return None


def require_root():
    root = find_root()
    if root is None:
        sys.exit(
            f"No {CONFIG} found in this folder or any folder above it.\n"
            "This is not a building-software project yet. Run scaffold.py first."
        )
    return root


def load_config(root):
    try:
        return json.loads((root / CONFIG).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Cannot read {CONFIG}: {e}")


def save_config(root, cfg):
    (root / CONFIG).write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


# ---------- the owner's approvals and the settings they lock ----------
#
# .build/approvals.json is written by two things only, both outside the build
# session's reach: the plugin's prompt hook, when the owner's own message holds a
# line such as APPROVE BRIEF, and `status.py --approve-settings`, which the owner
# runs in their own terminal. The guard hook refuses every other way of changing it.

def load_approvals(root):
    try:
        data = json.loads((root / APPROVALS).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.setdefault("gates", {})
    data.setdefault("settings", None)
    data.setdefault("settings_changes", [])
    return data


def save_approvals(root, data):
    f = root / APPROVALS
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def approved(root, gate):
    return gate in load_approvals(root)["gates"]


def approve_line(gate):
    return f"APPROVE {gate.upper()}"


def protected(cfg):
    """The settings that decide what the checks check. Once the owner has approved
    a document gate these are locked: a build session may tighten them, not loosen them."""
    commands = cfg.get("commands", {}) or {}
    return {
        "size": cfg.get("size", "full"),
        "commands": {k: (commands.get(k) or "").strip() for k in ("static", "test", "audit", "secrets")},
        "production_markers": [m for m in cfg.get("production_markers", []) if m],
        "server_only_keys": [m for m in cfg.get("server_only_keys", []) if m],
        "browser_paths": [m for m in cfg.get("browser_paths", []) if m],
        "secrets_allow": [m for m in cfg.get("secrets_allow", []) if m],
        "always_in_scope": [m for m in cfg.get("always_in_scope", []) if m],
    }


def is_skip(cmd):
    return (cmd or "").strip().lower().startswith("skip:")


def weakened(locked, live):
    """What `live` loosens compared with `locked` (both from protected()). Empty when nothing is looser."""
    out = []
    if locked["size"] == "full" and live["size"] != "full":
        out.append(f"size changed from full to {live['size']}")
    for k in ("static", "test", "audit", "secrets"):
        was, now = locked["commands"].get(k, ""), live["commands"].get(k, "")
        if was and now != was:
            out.append(f"the '{k}' command changed from `{was}` to `{now or 'empty'}`")
        elif not was and k in ("static", "test") and is_skip(now):
            out.append(f"the '{k}' check is switched off (`{now}`)")
    for k, what in (("production_markers", "production marker"), ("server_only_keys", "server-only key"),
                    ("browser_paths", "browser path")):
        for m in locked[k]:
            if m not in live[k]:
                out.append(f"{what} removed: {m}")
    for k, what in (("secrets_allow", "secret-scan exception"), ("always_in_scope", "always-in-scope file")):
        for m in live[k]:
            if m not in locked[k]:
                out.append(f"{what} added: {m}")
    return out


def settings_problems(root, cfg):
    """Loosened check settings that the owner has not approved. Empty before any approval exists."""
    locked = load_approvals(root)["settings"]
    if not locked:
        return []
    try:
        return weakened(locked, protected(cfg))
    except (KeyError, TypeError, AttributeError):
        return [f"{APPROVALS} cannot be read"]


def locked_markers(root, cfg):
    """Production markers from the config plus any the owner approved earlier, so removing one changes nothing."""
    locked = load_approvals(root)["settings"] or {}
    out = [m for m in cfg.get("production_markers", []) if m]
    return out + [m for m in locked.get("production_markers", []) if m not in out]


SETTINGS_COMMAND = 'python3 .build/status.py --approve-settings --reason "your reason"'


def gates_for(cfg):
    return SMALL_GATES if cfg.get("size") == "small" else FULL_GATES


def read(root, name):
    f = root / name
    return f.read_text(encoding="utf-8") if f.is_file() else None


# ---------- markdown parsing ----------

def sections(text):
    """Return [(level, title, body)]. A body runs to the next heading of the
    same or a higher level. Headings inside code fences are ignored."""
    lines = text.splitlines()
    heads = []
    in_fence = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    head_lines = {h[0] for h in heads}
    out = []
    for idx, (i, lvl, title) in enumerate(heads):
        end = len(lines)
        for j, lvl2, _ in heads[idx + 1:]:
            if lvl2 <= lvl:
                end = j
                break
        body = "\n".join(
            line for k, line in enumerate(lines[i + 1:end], i + 1) if k not in head_lines
        )
        out.append((lvl, title, body))
    return out


def children(secs, prefix):
    """Level-3 sections that sit under the level-2 section whose title starts with prefix."""
    out, inside = [], False
    for lvl, title, body in secs:
        if lvl == 2:
            inside = title.startswith(prefix)
        elif lvl == 3 and inside:
            out.append((title, body))
    return out


def top(secs, prefix):
    for lvl, title, body in secs:
        if lvl == 2 and title.startswith(prefix):
            return body
    return None


def fields(body):
    """Parse '- **Name:** value' lines. Indented lines and table rows that
    follow a field belong to that field."""
    out, cur = {}, None
    for line in body.splitlines():
        m = FIELD.match(line)
        if m:
            cur = m.group(1).strip().lower()
            out[cur] = m.group(2).strip()
        elif cur is not None and line.strip():
            if line.startswith((" ", "\t")) or line.strip().startswith("|"):
                out[cur] = (out[cur] + "\n" + line.strip()).strip()
            else:
                cur = None
    return out


def table_rows(text):
    """Data rows of the first markdown table in text (header and divider dropped)."""
    rows = [line for line in text.splitlines() if line.strip().startswith("|")]
    return rows[2:] if len(rows) >= 2 else []


def blank(value):
    return value is None or not value.strip()


# ---------- generic document check ----------

def generic(name, text, skip=("Review checklist",)):
    probs = []
    for n, line in enumerate(text.splitlines(), 1):
        if "<!--" in line:
            probs.append(f"{name}:{n}: template guidance comment still present; delete it once the section is written")
        if re.search(r"\bTODO\b", line):
            probs.append(f"{name}:{n}: TODO not filled in")
    if "[project name]" in text:
        probs.append(f"{name}: the title still says [project name]")
    clean = COMMENT.sub("", text)
    for lvl, title, body in sections(clean):
        if lvl == 1 or any(title.startswith(s) for s in skip):
            continue
        if not re.sub(r"^\s*-{3,}\s*$", "", body, flags=re.M).strip():
            probs.append(f"{name}: section '{title}' is empty (write 'None' if nothing applies)")
    return probs


def need_sections(name, text, wanted):
    titles = [t for _, t, _ in sections(COMMENT.sub("", text))]
    return [
        f"{name}: section '{w}' is missing"
        for w in wanted
        if not any(w.lower() in t.lower() for t in titles)
    ]


# ---------- per-document checks ----------

def check_prd(text):
    name = "PRD.md"
    wanted = ["Vision", "Users", "Problem", "Features", "Out of scope",
              "Constraints", "Success criteria", "Data we hold about people"]
    return generic(name, text) + need_sections(name, text, wanted)


def check_contract(text):
    name = "CONTRACT.md"
    probs = generic(name, text)
    secs = sections(COMMENT.sub("", text))

    s1 = top(secs, "§1")
    if s1 is None:
        probs.append(f"{name}: §1 Acceptance criteria is missing")
    elif not re.search(r"^\s*(?:[-*]|\d+\.)\s+\S", s1, re.M):
        probs.append(f"{name}: §1 lists no acceptance criteria")

    s3 = top(secs, "§3")
    entities = children(secs, "§3")
    if s3 is None:
        probs.append(f"{name}: §3 Data model is missing")
    elif not entities and not re.search(r"no stored data", s3, re.I):
        probs.append(f"{name}: §3 has no stored thing. Add one, or write 'No stored data.'")
    for title, body in entities:
        if not table_rows(body):
            probs.append(f"{name}: §3 '{title}' has no fields in its table")
        f = fields(body)
        for who in ("read", "write"):
            if blank(f.get(who)):
                probs.append(
                    f"{name}: §3 '{title}' does not say who may {who} it. "
                    f"Add a '**{who.capitalize()}:**' line. This is the access rule."
                )

    if top(secs, "§4") is None:
        probs.append(f"{name}: §4 Interfaces is missing")
    interfaces = children(secs, "§4")
    if top(secs, "§4") is not None and not interfaces:
        probs.append(f"{name}: §4 has no interface (endpoint, command, screen or function)")
    for title, body in interfaces:
        f = fields(body)
        for key in ("purpose", "happy path"):
            if blank(f.get(key)):
                probs.append(f"{name}: '{title}' has no {key}")
        auth = (f.get("authentication") or "").lower()
        if not auth.startswith(("required", "not required", "not applicable")):
            probs.append(
                f"{name}: '{title}' must say Authentication: required, not required, or not applicable"
            )
        errors = f.get("errors") or ""
        if not table_rows(errors) and not errors.lower().startswith("none:"):
            probs.append(
                f"{name}: '{title}' names no error. Add a row to its Errors table, or write 'none: reason'"
            )
        if auth.startswith("required") and not re.search(r"401|unauth", errors, re.I):
            probs.append(
                f"{name}: '{title}' requires login but has no error for a caller who is not logged in "
                "(a 401 or UNAUTHORIZED row)"
            )
    return probs


def check_architecture(text):
    name = "ARCHITECTURE.md"
    wanted = ["Summary", "Stack decision", "Diagram", "Parts", "Main flows", "Boundaries",
              "Environments", "Keys and secrets", "Platform checklists", "Decisions"]
    return generic(name, text) + need_sections(name, text, wanted)


def units(text):
    """Units from BUILD_SEQUENCE.md or BRIEF.md: [{'num', 'name', 'fields'}]."""
    out = []
    for lvl, title, body in sections(COMMENT.sub("", text)):
        m = UNIT.match(title)
        if lvl == 2 and m:
            out.append({"num": int(m.group(1)), "name": m.group(2).strip(), "fields": fields(body)})
    return out


def rung(proof, n):
    m = re.search(rf"rung\s*{n}\b[^:\n]*:\s*(.*)", proof, re.I)
    return m.group(1).strip() if m else None


def check_units(name, text):
    probs = []
    us = units(text)
    if not us:
        return [f"{name}: no units found. Each unit is a heading '## Unit N: name'"]
    if [u["num"] for u in us] != list(range(1, len(us) + 1)):
        probs.append(f"{name}: units must be numbered 1, 2, 3 ... in order")
    for u in us:
        f, label = u["fields"], f"{name}: Unit {u['num']}"
        for key in ("what it is", "kind", "tracer bullet", "files in scope", "access tests", "proof", "status"):
            if blank(f.get(key)):
                probs.append(f"{label} has no '{key}'")
        kind = (f.get("kind") or "").lower().split()[0:1]
        if kind and kind[0].strip(".,") not in KINDS:
            probs.append(f"{label}: Kind must be behaviour, visual or spike")
        tracer = (f.get("tracer bullet") or "").lower().startswith("yes")
        if tracer != (u["num"] == 1):
            probs.append(f"{label}: Unit 1, and only Unit 1, is the tracer bullet")
        proof = f.get("proof") or ""
        needed = [1, 2, 3, 4] + ([6] if tracer else [])
        for n in needed:
            if blank(rung(proof, n)):
                what = "the live check (deployed address and pipeline, or 'not deployable: reason')" if n == 6 else f"rung {n}"
                probs.append(f"{label}: Proof does not state {what}")
        status = (f.get("status") or "").lower()
        if status and not STATUS_OK.match(status):
            probs.append(f"{label}: Status must be 'not started', 'in progress' or 'verified YYYY-MM-DD commit'")
    return probs


def check_sequence(text):
    name = "BUILD_SEQUENCE.md"
    return generic(name, text) + check_units(name, text)


def check_brief(text):
    name = "BRIEF.md"
    wanted = ["Goal", "Who uses it", "Done criteria", "Out of scope", "Stack", "Data and secrets"]
    return generic(name, text) + need_sections(name, text, wanted) + check_units(name, text)


def release_items(text):
    out, cur = [], None
    for line in text.splitlines():
        m = ITEM.match(line)
        if m:
            cur = {"mark": m.group(1).lower(), "id": m.group(2), "title": m.group(3).strip(" ."), "evidence": ""}
            out.append(cur)
            continue
        e = EVIDENCE.match(line)
        if e and cur is not None:
            cur["evidence"] = e.group(1).strip()
    return out


def check_release(text, prefixes):
    name = "RELEASE.md"
    items = [i for i in release_items(text) if i["id"][0] in prefixes]
    if not items:
        return [f"{name}: no items found for this gate"]
    probs = []
    for i in items:
        tag = f"{name}: {i['id']} {i['title']}"
        if i["mark"] == " ":
            probs.append(f"{tag}: not done")
        elif not i["evidence"]:
            what = "waived with no reason" if i["mark"] == "w" else "marked done with no evidence"
            probs.append(f"{tag}: {what}. Fill in its Evidence line")
    return probs


# ---------- gates ----------

def _doc(root, name, check):
    text = read(root, name)
    return [f"{name} does not exist"] if text is None else check(text)


def _approved_doc(root, gate, check):
    """A document gate passes when the document is complete and the owner has approved it."""
    name = GATE_DOC[gate]
    probs = _doc(root, name, check)
    if not probs and not approved(root, gate):
        probs.append(
            f"{name} is complete but the owner has not approved it. After they have read it, "
            f"they reply with a line that says only: {approve_line(gate)}"
        )
    return probs


def gate_problems(root, cfg, gate):
    small = cfg.get("size") == "small"
    if gate == "frame":
        return _approved_doc(root, "frame", check_prd)
    if gate == "contract":
        return _approved_doc(root, "contract", check_contract)
    if gate == "architect":
        return _approved_doc(root, "architect", check_architecture)
    if gate == "slice":
        return _approved_doc(root, "slice", check_sequence)
    if gate == "brief":
        return _approved_doc(root, "brief", check_brief)
    if gate == "build":
        src = "BRIEF.md" if small else "BUILD_SEQUENCE.md"
        text = read(root, src)
        if text is None:
            return [f"{src} does not exist"]
        probs = []
        for u in units(text):
            f = u["fields"]
            if (f.get("kind") or "").lower().startswith("spike"):
                continue
            status = (f.get("status") or "not started").lower()
            if not status.startswith("verified"):
                probs.append(f"Unit {u['num']} ({u['name']}) is not verified: status is '{status}'")
            elif not (root / ".build" / "receipts" / f"unit-{u['num']}.json").is_file():
                probs.append(
                    f"Unit {u['num']} ({u['name']}) is marked verified but has no receipt. "
                    f"Run `python3 .build/verify.py --unit {u['num']}`; a pass writes the receipt"
                )
        return probs or ([] if units(text) else [f"{src} has no units"])
    if gate == "harden":
        return _doc(root, "RELEASE.md", lambda t: check_release(t, "HP")) + skipped_checks(root, cfg)
    if gate == "ship":
        return _doc(root, "RELEASE.md", lambda t: check_release(t, "S"))
    if gate == "finish":
        return _doc(root, "RELEASE.md", lambda t: check_release(t, "F")) + skipped_checks(root, cfg)
    raise ValueError(f"unknown gate: {gate}")


MANIFESTS = ("package.json", "Cargo.toml", "pyproject.toml", "requirements.txt", "Gemfile", "go.mod")


def skipped_checks(root, cfg):
    """A release gate does not pass while a check is switched off. The audit may
    be skipped only when the project has no dependency manifest."""
    probs = []
    commands = cfg.get("commands", {})
    for label in ("static", "test"):
        cmd = (commands.get(label) or "").strip()
        if not cmd or cmd.lower().startswith("skip:"):
            probs.append(f"{CONFIG}: the '{label}' check is not running ({cmd or 'empty'}). Set the command")
    audit = (commands.get("audit") or "").strip()
    if (not audit or audit.lower().startswith("skip:")) and any((root / m).is_file() for m in MANIFESTS):
        probs.append(f"{CONFIG}: the project has dependencies but the 'audit' check is not running ({audit or 'empty'})")
    return probs


def waiver(cfg, gate):
    for w in cfg.get("waivers", []):
        if w.get("gate") == gate:
            return w
    return None
