#!/usr/bin/env python3
"""Set up a building-software project: folder, Git repository, documents,
config file, check scripts and the verify command, then commit them.

Usage:
  python3 scaffold.py PATH --name my-app --size full
  python3 scaffold.py PATH --name rename-menus --size small
  python3 scaffold.py PATH --name vibemail-engine --size full --skip CONTRACT,BUILD_SEQUENCE,CLAUDE
  python3 scaffold.py PATH --update      refresh .build/ scripts and .claude/ files in an existing project
  python3 scaffold.py PATH --frontend    add DESIGN_SPEC.md and DESIGN.md

Never overwrites a document that already exists. --explain prints why each
step is done (on automatically inside the dojo).
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"
SCRIPTS = ["_lib.py", "status.py", "check_docs.py", "verify.py"]


def in_dojo(path):
    for d in [path, *path.parents]:
        f = d / "CLAUDE.md"
        try:
            if f.is_file() and f.read_text(encoding="utf-8").lstrip().startswith("# Dojo rules"):
                return True
        except OSError:
            pass
    return False


DOJO_LINE = (
    "\n**Dojo rules apply.** This project lives in the dojo. If the section \"Dojo rules\" is not already "
    "in your context, read the `CLAUDE.md` in the dojo root (two folders up) before doing anything. "
    "You are a Build session.\n\n"
)


class Steps:
    def __init__(self, explain, explain_dojo=False):
        self.explain = explain
        self.explain_dojo = explain_dojo  # the project sits inside the dojo: add its teaching line

    def did(self, what, why):
        print(f"  + {what}")
        if self.explain:
            print(f"      why: {why}")

    def kept(self, what):
        print(f"  = {what} (already there, left as it is)")


def copy_doc(src, dst, name, steps, why):
    """Copy a document template, filling in the project name. Never overwrites."""
    if dst.exists():
        steps.kept(dst.name)
        return
    text = src.read_text(encoding="utf-8").replace("[project name]", name)
    text = text.replace("[teaching line]\n", DOJO_LINE if steps.explain_dojo else "")
    dst.write_text(text, encoding="utf-8")
    steps.did(dst.name, why)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="project folder (created if missing)")
    ap.add_argument("--name", help="project name: lowercase, hyphens, no spaces")
    ap.add_argument("--size", choices=["full", "small"], help="full: seven stages. small: one BRIEF.md")
    ap.add_argument("--skip", default="", help="comma-separated documents to leave out, e.g. CONTRACT,CLAUDE")
    ap.add_argument("--update", action="store_true", help="refresh .build/ and .claude/ files only")
    ap.add_argument("--frontend", action="store_true", help="add the two design documents")
    ap.add_argument("--explain", action="store_true", help="say why each step is done")
    args = ap.parse_args()

    root = Path(args.path).expanduser().resolve()
    dojo = in_dojo(root)
    steps = Steps(args.explain or dojo, explain_dojo=dojo)

    if args.update or args.frontend:
        if not (root / "build.config.json").is_file():
            sys.exit(f"{root} has no build.config.json. Run scaffold without --update first.")
    else:
        if not args.name or not args.size:
            sys.exit("A new project needs --name and --size (full or small).")

    root.mkdir(parents=True, exist_ok=True)
    print(f"Project folder: {root}")

    if args.frontend:
        name = json.loads((root / "build.config.json").read_text(encoding="utf-8")).get("name") or root.name
        for f in sorted((TEMPLATES / "frontend").glob("*.md")):
            copy_doc(f, root / f.name, name, steps, "a design document: what each screen does, then how it looks")
        return

    # check scripts, copied into the project so it is self-contained and a pipeline can run them
    for s in SCRIPTS:
        dst = root / ".build" / s
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(SKILL / "scripts" / s, dst)
    steps.did(".build/ (status.py, check_docs.py, verify.py)",
              "the checks live inside the project, so they run the same on your machine and in an automated pipeline")

    # verify command (the reviewer agents come with the plugin and are not copied)
    for f in sorted((TEMPLATES / "shared" / "dot-claude").rglob("*")):
        if f.is_file():
            dst = root / ".claude" / f.relative_to(TEMPLATES / "shared" / "dot-claude")
            existed = dst.exists()
            if existed and not args.update:
                steps.kept(f".claude/{f.relative_to(TEMPLATES / 'shared' / 'dot-claude')}")
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dst)
            steps.did(f".claude/{f.relative_to(TEMPLATES / 'shared' / 'dot-claude')}",
                      "the /verify-unit command lives in the project, so it works in every session opened here")

    if args.update:
        print("Updated. Documents and build.config.json were not touched.")
        print("Commit the refreshed files on their own before the next unit; they are outside every unit's scope.")
        return

    # Git
    if (root / ".git").exists():
        steps.kept("Git repository")
    else:
        r = subprocess.run(["git", "init", "-q"], cwd=root, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"git init failed: {r.stderr.strip()}")
        steps.did("Git repository (git init)", "Git records every change, so each unit can be reviewed and undone")

    gi = root / ".gitignore"
    if gi.exists():
        steps.kept(".gitignore")
    else:
        shutil.copyfile(TEMPLATES / "shared" / "gitignore", gi)
        steps.did(".gitignore", "keeps secrets (.env) and generated files out of Git")

    # documents
    skip = {s.strip().upper().removesuffix(".MD") for s in args.skip.split(",") if s.strip()}
    for f in sorted((TEMPLATES / args.size).glob("*.md")):
        if f.stem.upper() in skip:
            print(f"  - {f.name} skipped (--skip)")
            continue
        copy_doc(f, root / f.name, args.name, steps,
                 "a document to fill in by interview; the gate for its stage checks it is complete")

    # config
    cfg_path = root / "build.config.json"
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        if cfg.get("size") != args.size:
            old, cfg["size"] = cfg.get("size"), args.size
            cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
            steps.did(f"build.config.json: size changed from {old} to {args.size}",
                      "the project now follows the gates of its new size; earlier documents are kept")
        else:
            steps.kept("build.config.json")
    else:
        cfg = json.loads((TEMPLATES / "shared" / "build.config.json").read_text(encoding="utf-8"))
        cfg["name"], cfg["size"] = args.name, args.size
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        steps.did("build.config.json", "names this project's own check, test and audit commands; the scripts read them from here")

    # first commit, so the scope check of Unit 1 sees only Unit 1's changes
    has_commit = subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=root, capture_output=True).returncode == 0
    if has_commit:
        print("  ! This repository already has commits. Commit the new files on their own before Unit 1;")
        print("    they are outside every unit's scope.")
    else:
        subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True)
        r = subprocess.run(["git", "commit", "-q", "-m", "Set up project with building-software"],
                           cwd=root, capture_output=True, text=True)
        if r.returncode == 0:
            steps.did("first commit: \"Set up project with building-software\"",
                      "the setup files are saved on their own, so Unit 1's commit holds only Unit 1's work")
        else:
            print("  ! Could not make the first commit (" + (r.stderr.strip().splitlines() or ["unknown reason"])[-1] + ").")
            print("    Commit the setup files yourself before Unit 1.")

    print()
    print("Next: python3 .build/status.py")


if __name__ == "__main__":
    main()
