"""Offline helpers for the v1 Markdown wiki format."""

import hashlib
import os
import re
import tempfile
from datetime import date
from pathlib import Path
from shutil import copytree

import yaml
from filelock import FileLock

from pustaka import skill_dir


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
    starter = skill_dir() / "assets" / "starter"
    copytree(starter, root)
    config = root / "wiki.yaml"
    text = config.read_text(encoding="utf-8")
    # Replace only the name line so the starter's explanatory comments survive.
    line = yaml.safe_dump({"name": name}, allow_unicode=True, width=1000)
    config.write_text(text.replace("name: My wiki\n", line, 1), encoding="utf-8")
    require(mapping(config.read_text(encoding="utf-8"))["name"] == name, "bad name")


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
        require(
            isinstance(refs, list) and refs and all(isinstance(r, str) for r in refs),
            "expected nonempty list of source ids",
        )
    return key


def load(root, overlay=None):
    overlay = overlay or {}
    root = root.resolve()

    def read(path):
        require(path.resolve().is_relative_to(root), f"path escapes wiki: {path}")
        if path in overlay:
            return overlay[path]
        return path.read_text(encoding="utf-8")

    config = mapping(read(root / "wiki.yaml"))
    require(
        type(config.get("version")) is int and config["version"] == 1,
        "expected version 1",
    )
    string(config, "name")
    providers = config.get("providers")
    require(isinstance(providers, dict), "expected providers mapping")
    for alias, provider in providers.items():
        require(
            isinstance(alias, str) and alias.strip() and isinstance(provider, dict),
            "invalid provider",
        )
        string(provider, "kind")
        string(provider, "root")

    require(config.get("layout", "flat") in ("flat", "nested"), "unknown layout")
    if config.get("layout") == "nested":
        root = root / "wiki"
    require(not root.is_symlink(), "invalid wiki directory")
    for item in root.rglob("*"):
        require(not item.is_symlink(), "symlinks are not supported in wiki pages")
    pages, identities, graph = {}, set(), {}
    for path in sorted(set(root.rglob("*.md")) | set(overlay)):
        text = read(path)
        graph[path] = set()
        for link in re.findall(r"\]\(([^\s)#]+\.md)(?:#[^)]*)?\)", text):
            if "://" in link:
                continue
            target = (path.parent / link).resolve()
            require(
                target.is_relative_to(root) and (target in overlay or target.is_file()),
                f"{path}: broken or external wiki link {link}",
            )
            graph[path].add(target)
        if path.name == "index.md" or path == root / "log.md":
            continue
        match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
        require(match, f"{path}: missing frontmatter")
        try:
            page = mapping(match[1])
            key = validate_page(page, providers, identities)
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
        require(key not in pages, f"{path}: duplicate id {key}")
        pages[key] = path, page

    require(
        root / "log.md" in graph and root / "index.md" in graph, "missing log or index"
    )
    seen, pending = set(), [root / "index.md"]
    while pending:
        path = pending.pop()
        if path not in seen:
            seen.add(path)
            pending.extend(graph.get(path, ()))
    for path in graph:
        require(path in seen or path == root / "log.md", f"unreachable: {path}")
    dependencies = {
        key: [] for key, (_, page) in pages.items() if page["type"] == "source"
    }
    for path, page in pages.values():
        if page["type"] == "source":
            continue
        for ref in page["sources"]:
            require(ref in dependencies, f"{path}: unknown source {ref}")
            require(pages[ref][0] in graph[path], f"{path}: missing link to {ref}")
            dependencies[ref].append(path.relative_to(root))
    return config, root, pages, dependencies


def digest(content):
    return "sha256:" + hashlib.sha256(content.encode()).hexdigest()


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(content.encode())
            f.flush()
            f.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def summary(path, page):
    text = path.read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[1].strip()
    return dict(
        id=page["id"],
        type=page["type"],
        status=page["status"],
        title=body.splitlines()[0].lstrip("# ") if body else page["id"],
        excerpt=body[:240],
        etag=digest(text),
    )


class Wiki:
    """Serialize cooperating clients and validate candidate edits before publication."""

    def __init__(self, root):
        self.base = Path(root).resolve(strict=True)
        self.lock = FileLock(str(self.base / ".wiki.lock"), timeout=10)

    def query(self, action, value=""):
        with self.lock:
            config, root, pages, _ = load(self.base)
            if action == "index":
                return dict(
                    name=config["name"],
                    index=(root / "index.md").read_text(encoding="utf-8"),
                    providers={k: v["kind"] for k, v in config["providers"].items()},
                    pages=[summary(*p) for p in pages.values()],
                )
            if action == "read":
                require(value in pages, "unknown page id")
                path, page = pages[value]
                text = path.read_text(encoding="utf-8")
                return dict(markdown=text, etag=digest(text))
            require(action == "search" and value.strip(), "empty search")
            words = set(value.casefold().split())
            hits = []
            for path, page in pages.values():
                text = path.read_text(encoding="utf-8").casefold()
                score = sum(word in text for word in words)
                if score:
                    hits.append((score, summary(path, page)))
            return dict(results=[hit for _, hit in sorted(hits, key=lambda x: -x[0])])

    def write(
        self,
        action,
        *,
        id,
        title,
        body,
        etag=None,
        provider=None,
        source_id=None,
        locator=None,
        revision=None,
        sources=None,
        kind="topic",
        status="current",
    ):
        require(
            isinstance(id, str)
            and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", id)
            and id != "index",
            "invalid page id",
        )
        require(
            title.strip() and len(title.splitlines()) == 1 and body.strip(),
            "title and body required",
        )
        day = date.today().isoformat()
        with self.lock:
            config, root, pages, deps = load(self.base)
            page = dict(id=id, status=status)
            if action == "ingest":
                require(provider in config["providers"], "unknown provider")
                for key, (path, other) in pages.items():
                    if other["type"] == "source" and (
                        other["provider"],
                        other["source_id"],
                    ) == (provider, source_id):
                        require(key == id, f"duplicate source: reuse {key}")
                page.update(
                    type="source",
                    provider=provider,
                    source_id=source_id,
                    locator=locator,
                    revision=revision,
                    checked=day,
                )
                folder = "sources"
            else:
                require(
                    action == "update" and kind in ("topic", "entity", "decision"),
                    "invalid type",
                )
                require(
                    isinstance(sources, list)
                    and sources
                    and all(s in deps for s in sources),
                    "unknown source",
                )
                page.update(type=kind, sources=sources, updated=day)
                folder = {
                    "topic": "topics",
                    "entity": "entities",
                    "decision": "decisions",
                }[kind]
            path = root / folder / f"{id}.md"
            if id in pages:
                path, old = pages[id]
                require(old["type"] == page["type"], "cannot change type")
                if action == "ingest":
                    require(
                        (old["provider"], old["source_id"]) == (provider, source_id),
                        "cannot change source identity",
                    )
                page = {**old, **page}
            else:
                require(not path.exists(), "path occupied")
            previous = path.read_text(encoding="utf-8") if path.exists() else None
            if previous:
                require(
                    etag == digest(previous), "revision conflict: read page and merge"
                )
            else:
                require(etag is None, "page missing")
            content = f"---\n{yaml.safe_dump(page, sort_keys=False, allow_unicode=True)}---\n\n# {title}\n\n{body.strip()}\n"
            if action == "update":
                for ref in sources:
                    link = Path(os.path.relpath(pages[ref][0], path.parent)).as_posix()
                    if f"]({link})" not in content:
                        content += f"\n- [{ref}]({link})\n"
            result = dict(
                id=id, etag=digest(content), affected=[str(p) for p in deps.get(id, [])]
            )
            if content == previous:
                return dict(result, changed=False)
            idx, log = root / "index.md", root / "log.md"
            before = {
                path: previous,
                idx: idx.read_text(encoding="utf-8"),
                log: log.read_text(encoding="utf-8"),
            }
            rel = path.relative_to(root).as_posix()
            label = title.replace("[", "").replace("]", "")
            entry = f"- [{label}]({rel})"
            index = before[idx]
            if previous is None:
                index = index.rstrip() + "\n" + entry + "\n"
            else:
                index = re.sub(
                    r"(?m)^- \[[^\n]*?\]\(" + re.escape(rel) + r"\)",
                    lambda _: entry,
                    index,
                )
            changes = {
                path: content,
                idx: index,
                log: before[log].rstrip("\n") + f"\n- {day} {action} {id}\n",
            }
            # A second agent may query the wiki before synthesis finishes.
            # Invalidate dependent pages in the same locked edit as their source.
            if action == "ingest" and previous:
                for dependent, meta in pages.values():
                    if (
                        meta["type"] == "source"
                        or id not in meta["sources"]
                        or meta["status"] != "current"
                    ):
                        continue
                    original = dependent.read_text(encoding="utf-8")
                    header, md = original.split("\n---\n", 1)
                    before[dependent] = original
                    header = re.sub(
                        r"(?m)^status: +(?:current|'current'|\"current\")(?= *($|#))",
                        "status: stale",
                        header,
                    )
                    if mapping(header[4:]).get("status") != "stale":
                        header = (
                            "---\n"
                            + yaml.safe_dump(
                                {**meta, "status": "stale"},
                                sort_keys=False,
                                allow_unicode=True,
                            ).rstrip()
                        )
                    changes[dependent] = header + "\n---\n" + md
            load(self.base, changes)
            saved = []
            try:
                for dest, text in changes.items():
                    require(
                        (dest.read_text(encoding="utf-8") if dest.exists() else None)
                        == before[dest],
                        "concurrent edit",
                    )
                    if before[dest] != text:
                        atomic(dest, text)
                        saved.append(dest)
            except Exception:
                for dest in reversed(saved):
                    if before[dest] is None:
                        dest.unlink()
                    else:
                        atomic(dest, before[dest])
                raise
            return dict(result, changed=True)
