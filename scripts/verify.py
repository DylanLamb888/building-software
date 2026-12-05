#!/usr/bin/env python3
"""Run the mechanical checks for the current build unit and print a fixed report.

Usage:
  python3 verify.py             check the unit that is in progress
  python3 verify.py --unit 3    check a named unit
  python3 verify.py --ci        for an automated pipeline: skips the scope check
                                and the local-environment check

Checks: static, tests, scope, secrets, dependencies, settings. The run-it check (rung 4)
cannot be done by a script; this prints what must be done by hand.
Reports only. Exit code 0 when every check passes, 1 otherwise.
"""
import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

import _lib as lib

ALWAYS_IN_SCOPE = [
    "BUILD_SEQUENCE.md", "BRIEF.md", "AUDIT_LOG.md", "ARCHITECTURE.md", "RELEASE.md", lib.CONFIG, lib.APPROVALS,
]
LOCKFILES = {
    "package.json": ["package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock"],
    "Cargo.toml": ["Cargo.lock"],
    "pyproject.toml": ["uv.lock", "poetry.lock", "pdm.lock", "requirements.txt"],
    "Gemfile": ["Gemfile.lock"],
    "go.mod": ["go.sum"],
}
ENV_TEMPLATES = (".env.example", ".env.sample", ".env.template")
LOCAL_ENV = (".env", ".env.local", ".env.development", ".env.development.local")
SKIPPED = [  # each pattern captures a count of skipped tests
    re.compile(r"(\d+)\s+(?:tests?\s+)?(?:skipped|pending|todo|ignored)\b", re.I),
    re.compile(r"\bskipped\s*=\s*(\d+)", re.I),
    # a test marked "expected to fail" does not run as a test either
    re.compile(r"\b(?:expected failures|unexpected successes)\s*=\s*(\d+)", re.I),
    re.compile(r"(\d+)\s+(?:xfailed|xpassed)\b", re.I),
]
SKIP_LINE = re.compile(r"^\s*--- SKIP", re.M)


def count_skipped(output):
    return sum(int(n) for pat in SKIPPED for n in pat.findall(output)) + len(SKIP_LINE.findall(output))

SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("secret key (sk-...)", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
    ("payment secret key", re.compile(r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("signed token (JWT)", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("hard-coded credential", re.compile(
        r"""(?ix)\b[\w\-]*(?:secret|token|passwd|password|api[_\-]?key|private[_\-]?key)[\w\-]*
            \s*[:=]\s*["']([^"'\s]{16,})["']""")),
]
PLACEHOLDER = re.compile(r"(?i)your|example|xxxx|changeme|placeholder|<|\$\{|process\.env|os\.environ")


def sh(cmd, root, timeout=1800):
    try:
        r = subprocess.run(cmd, shell=True, cwd=root, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout} seconds"


def tail(text, n=15):
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return "\n".join("      " + line for line in lines[-n:])


def run_command(label, cmd, root):
    """Returns (state, detail). An empty command is a failure: it must be set, or skipped with a reason."""
    cmd = (cmd or "").strip()
    if not cmd:
        return "FAIL", f"no '{label}' command in {lib.CONFIG}. Set it, or write \"skip: reason\"."
    if cmd.lower().startswith("skip:"):
        return "SKIPPED", cmd[5:].strip() or "no reason given"
    code, out = sh(cmd, root)
    if code != 0:
        return "FAIL", f"`{cmd}` exited {code}\n{tail(out)}"
    return "PASS", f"`{cmd}` exited 0", out


def git_files(root):
    code, out = sh("git ls-files -co --exclude-standard", root)
    return [f for f in out.splitlines() if f.strip()] if code == 0 else None


def tracked(root):
    code, out = sh("git ls-files", root)
    return set(out.splitlines()) if code == 0 else set()


def changed(root):
    code, out = sh("git status --porcelain --untracked-files=all", root)
    if code != 0:
        return None
    files = []
    for line in out.splitlines():
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        files.append(path.strip().strip('"'))
    return files


def scope_patterns(text):
    found = re.findall(r"`([^`]+)`", text)
    return found or [p.strip() for p in re.split(r"[,\n]", text) if p.strip()]


def in_scope(path, patterns):
    for pat in patterns:
        base = pat.rstrip("*").rstrip("/")
        if path == pat or fnmatch.fnmatch(path, pat):
            return True
        if base and (pat.endswith(("/", "*")) or (Path(base).suffix == "")) and path.startswith(base + "/"):
            return True
    return False


def pick_unit(us, wanted):
    """The unit being worked on: the one in progress; else the last unit marked
    verified whose commit is not recorded yet (the moment between marking it and
    committing it); else the first not started; else the last unit."""
    if wanted is not None:
        return next((u for u in us if u["num"] == wanted), None)

    def status(u):
        return (u["fields"].get("status") or "not started").lower()

    for u in us:
        if status(u).startswith("in progress"):
            return u
    pending = [u for u in us if status(u).startswith("verified") and not re.search(r"\b[0-9a-f]{7,40}\b", status(u))]
    if pending:
        return pending[-1]
    for u in us:
        if status(u).startswith("not started"):
            return u
    return us[-1] if us else None


def fingerprint(root, patterns):
    """A hash of the unit's files in scope, so a receipt records what was checked."""
    import hashlib
    h = hashlib.sha256()
    for name in sorted(git_files(root) or []):
        if in_scope(name, patterns):
            try:
                h.update(name.encode() + b"\0" + (root / name).read_bytes() + b"\0")
            except OSError:
                pass
    return h.hexdigest()[:16]


def write_receipt(root, unit, patterns):
    import json
    d = root / ".build" / "receipts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"unit-{unit['num']}.json").write_text(
        json.dumps({"unit": unit["num"], "name": unit["name"], "fingerprint": fingerprint(root, patterns)}, indent=2) + "\n"
    )


def readable(path):
    try:
        if path.stat().st_size > 1_000_000:
            return None
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data:
        return None
    return data.decode("utf-8", errors="replace")


def check_secrets(root, cfg, ci):
    findings = []
    files = git_files(root)
    if files is None:
        return ["this folder is not a Git repository"]
    allow = cfg.get("secrets_allow", [])
    lock_names = {n for names in LOCKFILES.values() for n in names}
    server_only = [k for k in cfg.get("server_only_keys", []) if k]
    browser_paths = [p.rstrip("/") + "/" for p in cfg.get("browser_paths", []) if p]

    for name in tracked(root):
        base = Path(name).name
        if (base == ".env" or base.startswith(".env.")) and base not in ENV_TEMPLATES:
            findings.append(f"{name}: an environment file is tracked by Git. Remove it from Git and add it to .gitignore")

    for name in files:
        base = Path(name).name
        if base in lock_names or name == lib.CONFIG or any(a in name for a in allow):
            continue
        if base == ".env" or (base.startswith(".env.") and base not in ENV_TEMPLATES):
            continue  # ignored local environment files are where secrets belong
        text = readable(root / name)
        if text is None:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if any(a in line for a in allow):
                continue
            for label, pat in SECRET_PATTERNS:
                m = pat.search(line)
                if not m:
                    continue
                value = m.group(1) if m.groups() else m.group(0)
                if label == "hard-coded credential" and PLACEHOLDER.search(value):
                    continue
                findings.append(f"{name}:{n}: {label} (value hidden)")
                break
        if server_only and any(name.startswith(p) for p in browser_paths):
            for key in server_only:
                if key in text:
                    findings.append(f"{name}: server-only key name '{key}' appears in code that is sent to the browser")

    if not ci:
        markers = [m for m in cfg.get("production_markers", []) if m]
        for env in LOCAL_ENV:
            text = readable(root / env)
            if text and any(m in text for m in markers):
                findings.append(
                    f"{env}: holds a production value. The build session works with development credentials only"
                )
    return findings


def check_dependencies(root, cfg):
    problems = []
    for manifest, locks in LOCKFILES.items():
        if (root / manifest).is_file() and not any((root / lock).is_file() for lock in locks):
            problems.append(f"{manifest} exists but no lockfile ({' / '.join(locks[:3])}) is present. Commit one")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--unit", type=int, help="unit number (default: the unit in progress)")
    ap.add_argument("--ci", action="store_true", help="pipeline mode: skip scope and local-environment checks")
    args = ap.parse_args()

    root = lib.require_root()
    cfg = lib.load_config(root)
    commands = cfg.get("commands", {})
    src = "BRIEF.md" if cfg.get("size") == "small" else "BUILD_SEQUENCE.md"
    text = lib.read(root, src)
    us = lib.units(text) if text else []
    unit = pick_unit(us, args.unit)

    results = []  # (label, state, detail)

    # 1. static
    r = run_command("static", commands.get("static"), root)
    results.append(("static", r[0], r[1]))

    # 2. tests
    r = run_command("test", commands.get("test"), root)
    state, detail = r[0], r[1]
    if state == "PASS":
        skipped = count_skipped(r[2])
        if skipped:
            state, detail = "FAIL", (f"{skipped} test(s) skipped or marked as expected to fail. "
                                     f"Either one counts as a failure\n{tail(r[2], 6)}")
    results.append(("tests", state, detail))

    # 3. scope
    if args.ci:
        results.append(("scope", "SKIPPED", "pipeline mode"))
    elif unit is None:
        results.append(("scope", "FAIL", f"no unit is in progress in {src}. Name one with --unit N"))
    else:
        files = changed(root)
        patterns = scope_patterns(unit["fields"].get("files in scope") or "")
        allowed = ALWAYS_IN_SCOPE + cfg.get("always_in_scope", []) + [n for v in LOCKFILES.values() for n in v] + list(LOCKFILES)
        if files is None:
            results.append(("scope", "FAIL", "this folder is not a Git repository"))
        else:
            outside = [f for f in files if not in_scope(f, patterns) and f not in allowed
                       and not f.startswith(".build/receipts/")]
            if outside:
                results.append(("scope", "FAIL", "changed outside this unit's files in scope:\n" + "\n".join(f"      {f}" for f in outside)))
            else:
                results.append(("scope", "PASS", f"{len(files)} changed file(s), all in scope"))

    # 4. secrets
    found = check_secrets(root, cfg, args.ci)
    extra = (commands.get("secrets") or "").strip()
    if extra and not extra.lower().startswith("skip:"):
        code, out = sh(extra, root)
        if code != 0:
            found.append(f"`{extra}` exited {code}\n{tail(out, 8)}")
    if found:
        results.append(("secrets", "FAIL", "\n".join(f"      {f}" for f in found).strip()))
    else:
        results.append(("secrets", "PASS", "no secret found by the built-in scan"))

    # 5. dependencies
    dep = check_dependencies(root, cfg)
    r = run_command("audit", commands.get("audit"), root)
    if dep or r[0] == "FAIL":
        detail = "\n".join(f"      {d}" for d in dep + ([r[1]] if r[0] == "FAIL" else [])).strip()
        results.append(("dependencies", "FAIL", detail))
    else:
        results.append(("dependencies", r[0], "lockfile present; audit: " + r[1]))

    # 6. settings: nothing loosened since the owner approved them
    loosened = lib.settings_problems(root, cfg)
    if loosened:
        results.append(("settings", "FAIL", "loosened since the owner approved them:\n"
                        + "\n".join(f"      {c}" for c in loosened)
                        + f"\n      Change them back, or the owner runs: {lib.SETTINGS_COMMAND}"))
    else:
        results.append(("settings", "PASS", "check settings are as the owner approved them"
                        if lib.load_approvals(root)["settings"] else "no approval recorded yet"))

    # report
    title = f"Unit {unit['num']}: {unit['name']}" if unit else "no unit selected"
    print(f"VERIFY  {cfg.get('name') or root.name}  |  {title}")
    for label, state, detail in results:
        print(f"  {label:<13} {state:<8} {detail}")

    if unit and not args.ci:
        proof = unit["fields"].get("proof") or ""
        print()
        print("  run it        MANUAL   " + (lib.rung(proof, 4) or "no rung 4 stated"))
        if (unit["fields"].get("tracer bullet") or "").lower().startswith("yes"):
            print("  live          MANUAL   " + (lib.rung(proof, 6) or "no rung 6 stated"))
        access = unit["fields"].get("access tests") or ""
        print("  access tests  CONFIRM  " + (access or "none stated") + "  (these must be among the passing tests)")

    failures = [label for label, state, _ in results if state == "FAIL"]
    print()
    if failures:
        print("UNIT FAILED: " + ", ".join(failures))
        sys.exit(1)
    if unit and not args.ci:
        write_receipt(root, unit, scope_patterns(unit["fields"].get("files in scope") or ""))
        print(f"Receipt written: .build/receipts/unit-{unit['num']}.json (a unit counts as verified only with its receipt).")
    print("MECHANICAL CHECKS PASSED. The unit is verified only after the MANUAL lines are done and their real output is shown.")


if __name__ == "__main__":
    main()
