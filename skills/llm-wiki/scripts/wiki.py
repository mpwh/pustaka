"""Manage one Markdown wiki. Write commands accept a JSON object on stdin."""

import argparse
import json
import sys
from pathlib import Path

import yaml
from wiki_core import Wiki, initialize, load, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in (
        "init",
        "check",
        "affected",
        "index",
        "search",
        "read",
        "ingest",
        "update",
    ):
        command = commands.add_parser(action)
        command.add_argument("root", type=Path)
        if action == "init":
            command.add_argument("--name", required=True)
        if action == "affected":
            command.add_argument("source")
        if action in ("read", "search"):
            command.add_argument("value")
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
