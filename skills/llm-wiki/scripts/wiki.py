"""Command-line interface for one LLM Wiki knowledge base. Run with --help."""

import argparse
import json
import sys
from pathlib import Path

import yaml
from wiki_core import Wiki, initialize, load, require

COMMANDS = {
    "init": "create a new knowledge base (wiki.yaml, raw/, wiki/)",
    "index": "print the index and a one-line summary of every page (JSON)",
    "search": "find pages that mention the given words (JSON)",
    "read": "print one page and its etag (JSON)",
    "ingest": "save a source card; reads a JSON object from stdin",
    "update": "save a topic, entity or decision page; reads JSON from stdin",
    "affected": "list pages that cite the given source card",
    "check": "validate links, ids, metadata and sources",
}


def main():
    parser = argparse.ArgumentParser(
        description="Manage one LLM Wiki knowledge base.",
        epilog="Example: wiki.py search ./my-wiki 'saturday hours'",
    )
    commands = parser.add_subparsers(dest="action", required=True, metavar="COMMAND")
    for action, help in COMMANDS.items():
        command = commands.add_parser(action, help=help, description=help)
        command.add_argument("root", type=Path, help="knowledge base folder")
        if action == "init":
            command.add_argument("--name", required=True, help="display name")
        if action == "affected":
            command.add_argument("source", help="source card id, e.g. src-hours")
        if action == "read":
            command.add_argument("value", metavar="id", help="page id")
        if action == "search":
            command.add_argument("value", metavar="query", help="words to find")
    args = parser.parse_args()
    try:
        if args.action == "init":
            initialize(args.root, args.name)
        if args.action in ("index", "read", "search", "ingest", "update"):
            wiki = Wiki(args.root)
            if args.action in ("ingest", "update"):
                result = wiki.write(args.action, **json.load(sys.stdin))
            else:
                result = wiki.query(args.action, getattr(args, "value", ""))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        dependencies = load(args.root)[3]
        if args.action == "affected":
            require(args.source in dependencies, "unknown source id")
            for path in dependencies[args.source]:
                print(path)
        else:
            print(f"OK: {len(dependencies)} sources")
    except (OSError, TypeError, ValueError, yaml.YAMLError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
