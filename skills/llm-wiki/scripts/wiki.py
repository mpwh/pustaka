"""Offline helpers for the v1 Markdown wiki format."""
import argparse
import re
from datetime import date
from pathlib import Path
from shutil import copytree

import yaml


def require(condition, message):
    if not condition:
        raise ValueError(message)


def string(record, key):
    value = record.get(key)
    require(isinstance(value, str) and value.strip(), f"expected string for {key}")
    return value


def mapping(text):
    record = yaml.safe_load(text)
    require(isinstance(record, dict), "expected YAML mapping")
    return record


def initialize(root, name):
    require(name.strip(), "empty wiki name")
    starter = Path(__file__).resolve().parents[1] / "assets" / "starter"
    copytree(starter, root)
    config = root / "wiki.yaml"
    data = mapping(config.read_text(encoding="utf-8"))
    data["name"] = name
    config.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def validate_page(page, providers, identities):
    key = string(page, "id")
    require(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key), "invalid id")
    kind = string(page, "type")
    source = kind == "source"
    date.fromisoformat(string(page, "checked" if source else "updated"))
    statuses = {"current", "stale", "unavailable" if source else "disputed"}
    require(string(page, "status") in statuses, "invalid status")
    if source:
        alias = string(page, "provider")
        require(alias in providers, f"unknown provider {alias}")
        identity = alias, string(page, "source_id")
        require(identity not in identities, f"duplicate source {identity}")
        identities.add(identity)
        string(page, "locator")
        require("revision" in page, "missing revision")
        if page["revision"] is not None:
            string(page, "revision")
    else:
        require(kind in ("topic", "entity", "decision"), "unknown type")
        refs = page.get("sources")
        require(isinstance(refs, list) and refs and all(isinstance(r, str) for r in refs),
                "expected nonempty list of source ids")
    return key


def inspect(root):
    root = root.resolve()

    def read(path):
        require(path.resolve().is_relative_to(root), f"path escapes wiki: {path}")
        return path.read_text(encoding="utf-8")

    config = mapping(read(root / "wiki.yaml"))
    require(type(config.get("version")) is int and config["version"] == 1, "expected version 1")
    string(config, "name")
    providers = config.get("providers")
    require(isinstance(providers, dict), "expected providers mapping")
    for alias, provider in providers.items():
        require(isinstance(alias, str) and alias.strip() and isinstance(provider, dict),
                "invalid provider")
        string(provider, "kind")
        string(provider, "root")

    pages, identities, graph = {}, set(), {}
    for path in sorted(root.rglob("*.md")):
        text = read(path)
        graph[path] = set()
        for link in re.findall(r'\]\(([^\s)#]+\.md)(?:#[^)]*)?\)', text):
            if "://" in link:
                continue
            target = (path.parent / link).resolve()
            require(target.is_relative_to(root) and target.is_file(),
                    f"{path}: broken or external wiki link {link}")
            graph[path].add(target)
        if path.name == "index.md" or path == root / "log.md":
            continue
        match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.S)
        require(match, f"{path}: missing frontmatter")
        try:
            page = mapping(match[1])
            key = validate_page(page, providers, identities)
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
        require(key not in pages, f"{path}: duplicate id {key}")
        pages[key] = path, page

    require(root / "log.md" in graph and root / "index.md" in graph, "missing log or index")
    seen, pending = set(), [root / "index.md"]
    while pending:
        path = pending.pop()
        if path not in seen:
            seen.add(path)
            pending.extend(graph.get(path, ()))
    for path in graph:
        require(path in seen or path == root / "log.md", f"unreachable: {path}")
    dependencies = {key: [] for key, (_, page) in pages.items() if page["type"] == "source"}
    for path, page in pages.values():
        if page["type"] == "source":
            continue
        for ref in page["sources"]:
            require(ref in dependencies, f"{path}: unknown source {ref}")
            require(pages[ref][0] in graph[path], f"{path}: missing link to {ref}")
            dependencies[ref].append(path.relative_to(root))
    return dependencies


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("init", "check", "affected"):
        command = commands.add_parser(action)
        command.add_argument("root", type=Path)
        if action == "init":
            command.add_argument("--name", required=True)
        if action == "affected":
            command.add_argument("source")
    args = parser.parse_args()
    try:
        if args.action == "init":
            initialize(args.root, args.name)
        dependencies = inspect(args.root)
        if args.action == "affected":
            require(args.source in dependencies, "unknown source id")
            for path in dependencies[args.source]:
                print(path)
        else:
            print(f"OK: {len(dependencies)} sources")
    except (OSError, ValueError, yaml.YAMLError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
