"""The `pustaka` command. Run `pustaka --help`."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from pustaka import __version__, skill_dir
from pustaka.core import Wiki, initialize, load, require

INSTALL = "uv tool install pustaka"
SKILL_HOMES = (".claude/skills", ".agents/skills")  # Claude Code, Codex

AGENTS = """# {name} knowledge base

This repository is a [Pustaka](https://github.com/mpwh/pustaka) knowledge base.
Original documents stay where `wiki.yaml` says (local `raw/`, Google Drive, …).
`wiki/` holds the summaries and pages that agents write.

## Setup (once per machine)

`pustaka --version` must work. If it does not, install it:

    {install}

## Rules

- Use the `pustaka` skill for any question about, or change to, this knowledge.
- Start from `wiki/index.md`. Open an original only for exact wording or fresh facts.
- Never edit original documents. Write the wiki only with `pustaka ingest` and `pustaka update`.
- Run `pustaka check` before committing.
- Never archive a source without the user's agreement.

## Scope

Rules for which documents belong here. Agents follow them during ingest and source audits.

- (example) Only the "Strategy" and "Finance" folders in Drive.
- (example) Ignore files whose names start with DRAFT.
"""

COMMANDS = {
    "new": "create a ready-to-use knowledge base folder (skill, AGENTS.md, git)",
    "index": "print the index and a one-line summary of every page (JSON)",
    "search": "find pages that mention the given words (JSON)",
    "read": "print one page and its etag (JSON)",
    "ingest": "save a source card; reads a JSON object from stdin",
    "update": "save a topic, entity or decision page; reads JSON from stdin",
    "affected": "list pages that cite the given source card",
    "sources": "list every source card: where it lives, last checked, used by (JSON)",
    "archive": "retire a source or page into archive/, with pages that relied only on it",
    "check": "validate links, ids, metadata and sources",
    "serve": "run the MCP server for this knowledge base",
    "update-skill": "refresh the skill copies in this knowledge base",
}


def drive_id(value):
    """Accept a Drive folder URL or a bare folder id."""
    match = re.search(r"/folders/([\w-]+)", value) or re.search(
        r"[?&]id=([\w-]+)", value
    )
    folder = match[1] if match else value.strip()
    require(re.fullmatch(r"[\w-]{10,}", folder), f"not a Google Drive folder: {value}")
    return folder


def install_skill(root):
    for home in SKILL_HOMES:
        target = root / home / "pustaka"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(
            skill_dir(), target, ignore=shutil.ignore_patterns("__pycache__")
        )


def new(root, name, drive, git):
    name = name or root.name.replace("-", " ").title()
    folder = drive_id(drive) if drive else None  # validate before creating anything
    initialize(root, name)
    if folder:
        config = root / "wiki.yaml"
        text = config.read_text(encoding="utf-8")
        block = re.search(r"(?m)^  # drive:\n(?:  #.*\n)+", text)
        entry = f'  drive:\n    kind: google-drive\n    root: "{folder}"\n'
        text = text.replace(block[0], entry) if block else text + entry
        config.write_text(text, encoding="utf-8")
        load(root)
    install_skill(root)
    (root / "AGENTS.md").write_text(
        AGENTS.format(name=name, install=INSTALL), encoding="utf-8"
    )
    (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    (root / ".gitignore").write_text(".wiki.lock\n", encoding="utf-8")
    if git and shutil.which("git"):
        subprocess.run(["git", "init", "-q", str(root)], check=True)
    print(f"Created {name} knowledge base in {root}")
    print(
        "Next: open this folder in Claude Code or Codex and ask it to ingest your documents."
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="pustaka",
        description="Pustaka: a Markdown knowledge base that AI agents build and read.",
        epilog="Example: pustaka new elevance-kb --drive https://drive.google.com/drive/folders/…",
    )
    parser.add_argument("--version", action="version", version=f"pustaka {__version__}")
    commands = parser.add_subparsers(dest="action", required=True, metavar="COMMAND")
    for action, text in COMMANDS.items():
        command = commands.add_parser(action, help=text, description=text)
        if action == "new":
            command.add_argument("root", type=Path, help="folder to create")
            command.add_argument("--name", help="display name (default: folder name)")
            command.add_argument("--drive", help="Google Drive folder URL or id")
            command.add_argument("--no-git", action="store_true", help="skip git init")
            continue
        command.add_argument(
            "-C",
            "--root",
            type=Path,
            default=Path("."),
            help="knowledge base folder (default: current folder)",
        )
        if action == "affected":
            command.add_argument("source", help="source card id, e.g. src-hours")
        if action == "read":
            command.add_argument("value", metavar="id", help="page id")
        if action == "search":
            command.add_argument("value", metavar="query", help="words to find")
        if action in ("search", "sources"):
            command.add_argument(
                "--archived", action="store_true", help="include archived pages"
            )
        if action == "archive":
            command.add_argument("value", metavar="id", help="source card or page id")
            command.add_argument("--reason", required=True, help="why it is retired")
        if action == "serve":
            command.add_argument(
                "--editor",
                action="store_true",
                help="allow wiki_ingest and wiki_update",
            )
            command.add_argument(
                "--transport",
                choices=["stdio", "streamable-http"],
                default="stdio",
                help="stdio for local agents (default), streamable-http for remote clients",
            )
            command.add_argument("--port", type=int, default=8000, help="HTTP port")
    args = parser.parse_args(argv)
    try:
        if args.action == "new":
            new(args.root, args.name, args.drive, not args.no_git)
        elif args.action == "serve":
            from pustaka.server import build

            http = args.transport != "stdio"
            build(args.root, args.editor, http, args.port).run(transport=args.transport)
        elif args.action == "update-skill":
            load(args.root)
            install_skill(args.root)
            print(f"Updated the skill in {args.root} to pustaka {__version__}")
        elif args.action in (
            "index",
            "read",
            "search",
            "sources",
            "ingest",
            "update",
            "archive",
        ):
            wiki = Wiki(args.root)
            if args.action in ("ingest", "update"):
                result = wiki.write(args.action, **json.load(sys.stdin))
            elif args.action == "archive":
                result = wiki.archive(args.value, args.reason)
            else:
                result = wiki.query(
                    args.action,
                    getattr(args, "value", ""),
                    include_archived=getattr(args, "archived", False),
                )
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            dependencies = load(args.root)[3]
            if args.action == "affected":
                require(args.source in dependencies, "unknown source id")
                for path in dependencies[args.source]:
                    print(path)
            else:
                print(f"OK: {len(dependencies)} sources")
    except (OSError, TypeError, ValueError, yaml.YAMLError, RuntimeError) as exc:
        parser.exit(1, f"pustaka: {exc}\n")


if __name__ == "__main__":
    main()
