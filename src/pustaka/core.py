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
    statuses = {"current", "stale", "archived", "unavailable" if source else "disputed"}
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


def load(root, overlay=None, reachable=True):
    overlay = overlay or {}
    root = root.resolve()

    def read(path):
        require(path.resolve().is_relative_to(root), f"path escapes wiki: {path}")
        if path in overlay:
            return overlay[path]
        return path.read_text(encoding="utf-8")

    def exists(path):
        # An overlay maps planned edits; None means the file is about to be removed.
        return overlay[path] is not None if path in overlay else path.is_file()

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
        if not exists(path):
            continue
        text = read(path)
        graph[path] = set()
        for link in re.findall(r"\]\(([^\s)#]+\.md)(?:#[^)]*)?\)", text):
            if "://" in link:
                continue
            target = (path.parent / link).resolve()
            require(
                target.is_relative_to(root) and exists(target),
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
        require(
            not reachable or path in seen or path == root / "log.md",
            f"unreachable: {path}",
        )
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


LINK = re.compile(r"\]\(([^\s)#]+\.md)(#[^)]*)?\)")


def title_of(text, fallback):
    body = text.split("\n---\n", 1)[1] if text.startswith("---\n") else text
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def with_status(text, status, **extra):
    """Rewrite a page's frontmatter with a new status and optional extra fields."""
    header, body = text[4:].split("\n---\n", 1)
    meta = {**mapping(header), "status": status, **extra}
    dumped = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)
    return f"---\n{dumped}---\n{body}"


def relink(text, old, new, moves):
    """Rewrite relative links in a file moving from `old` to `new`, following `moves`."""

    def fix(match):
        if "://" in match[1]:
            return match[0]
        target = (old.parent / match[1]).resolve()
        target = moves.get(target, target)
        return (
            f"]({Path(os.path.relpath(target, new.parent)).as_posix()}{match[2] or ''})"
        )

    return LINK.sub(fix, text)


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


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


SOURCES_HEADER = """# Sources

Every original document in this knowledge base: where it lives and when an agent last read it.
Generated by Pustaka; do not edit by hand.
"""

ARCHIVE_HEADER = """# Archive

Retired sources, and pages that relied only on them. Kept for history; hidden from the
index and from search unless asked. Generated by Pustaka; do not edit by hand.

"""


def rebuild_indexes(base, changes):
    """Regenerate sources/index.md and archive/index.md for a planned edit (nested layout)."""
    config, root, pages, deps = load(base, changes, reachable=False)
    if config.get("layout") != "nested":
        return {}
    files = {}
    text_of = {
        key: changes[path] if path in changes else path.read_text(encoding="utf-8")
        for key, (path, _) in pages.items()
    }
    active = sorted(
        (title_of(text_of[k], k), k)
        for k, (_, meta) in pages.items()
        if meta["type"] == "source" and meta["status"] != "archived"
    )
    archived = sorted(
        (str(meta.get("archived", "")), title_of(text_of[k], k), k)
        for k, (_, meta) in pages.items()
        if meta["status"] == "archived"
    )
    providers = config["providers"]
    if active or (root / "sources/index.md").exists():
        here = root / "sources"
        rows = [
            "| Source | Where | Last checked | Status | Used by |",
            "| --- | --- | --- | --- | --- |",
        ]
        for title, key in active:
            path, meta = pages[key]
            link = Path(os.path.relpath(path, here)).as_posix()
            kind = providers.get(meta["provider"], {}).get("kind", meta["provider"])
            locator = meta["locator"]
            where = (
                f"[{cell(kind)}]({locator})"
                if "://" in locator
                else f"{cell(kind)}: `{cell(locator)}`"
            )
            rows.append(
                f"| [{cell(title)}]({link}) | {where} | {meta['checked']} | {meta['status']} | {len(deps[key])} |"
            )
        has_archive = bool(archived) or (root / "archive/index.md").exists()
        note = (
            "Retired sources are in the [archive](../archive/index.md).\n"
            if has_archive
            else ""
        )
        files[here / "index.md"] = SOURCES_HEADER + note + "\n" + "\n".join(rows) + "\n"
    if archived or (root / "archive/index.md").exists():
        here = root / "archive"
        rows = ["| Page | Type | Archived | Reason |", "| --- | --- | --- | --- |"]
        for day, title, key in archived:
            path, meta = pages[key]
            link = Path(os.path.relpath(path, here)).as_posix()
            reason = cell(meta.get("archived_reason", ""))
            rows.append(
                f"| [{cell(title)}]({link}) | {meta['type']} | {day} | {reason} |"
            )
        files[here / "index.md"] = ARCHIVE_HEADER + "\n".join(rows) + "\n"
    index_path = root / "index.md"
    index = changes.get(index_path) or index_path.read_text(encoding="utf-8")
    extra = []
    if root / "sources/index.md" in files and "](sources/index.md)" not in index:
        extra.append(
            "- [All sources](sources/index.md) — every original document, where it lives, when it was last checked"
        )
    if root / "archive/index.md" in files and "](archive/index.md)" not in index:
        extra.append(
            "- [Archive](archive/index.md) — retired sources and pages, kept for history"
        )
    if extra:
        files[index_path] = index.rstrip() + "\n" + "\n".join(extra) + "\n"
    return files


class Wiki:
    """Serialize cooperating clients and validate candidate edits before publication."""

    def __init__(self, root):
        self.base = Path(root).resolve(strict=True)
        self.lock = FileLock(str(self.base / ".wiki.lock"), timeout=10)

    def query(self, action, value="", include_archived=False):
        with self.lock:
            config, root, pages, deps = load(self.base)
            visible = {
                k: v
                for k, v in pages.items()
                if include_archived or v[1]["status"] != "archived"
            }
            if action == "index":
                return dict(
                    name=config["name"],
                    index=(root / "index.md").read_text(encoding="utf-8"),
                    providers={k: v["kind"] for k, v in config["providers"].items()},
                    pages=[summary(*p) for p in visible.values()],
                    archived=len(pages) - len(visible),
                )
            if action == "read":
                require(value in pages, "unknown page id")
                path, page = pages[value]
                text = path.read_text(encoding="utf-8")
                return dict(markdown=text, etag=digest(text))
            if action == "sources":
                return dict(
                    sources=[
                        dict(
                            id=k,
                            title=title_of(path.read_text(encoding="utf-8"), k),
                            provider=meta["provider"],
                            source_id=meta["source_id"],
                            locator=meta["locator"],
                            revision=meta["revision"],
                            checked=str(meta["checked"]),
                            status=meta["status"],
                            used_by=[str(d) for d in deps[k]],
                        )
                        for k, (path, meta) in visible.items()
                        if meta["type"] == "source"
                    ]
                )
            require(action == "search" and value.strip(), "empty search")
            words = set(value.casefold().split())
            hits = []
            for path, page in visible.values():
                text = path.read_text(encoding="utf-8").casefold()
                score = sum(word in text for word in words)
                if score:
                    hits.append((score, summary(path, page)))
            return dict(results=[hit for _, hit in sorted(hits, key=lambda x: -x[0])])

    def publish(self, changes, before):
        """Validate planned edits (None = delete), then apply them all or none."""
        for path, text in rebuild_indexes(self.base, changes).items():
            if path not in before:
                before[path] = (
                    path.read_text(encoding="utf-8") if path.exists() else None
                )
            changes[path] = text
        load(self.base, changes)
        saved = []
        try:
            for dest, text in changes.items():
                current = dest.read_text(encoding="utf-8") if dest.exists() else None
                require(current == before[dest], "concurrent edit")
                if text == before[dest]:
                    continue
                if text is None:
                    dest.unlink()
                else:
                    atomic(dest, text)
                saved.append(dest)
        except Exception:
            for dest in reversed(saved):
                if before[dest] is None:
                    dest.unlink(missing_ok=True)
                else:
                    atomic(dest, before[dest])
            raise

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
            # Nested wikis list sources in the generated sources/index.md instead.
            listed_elsewhere = action == "ingest" and config.get("layout") == "nested"
            if previous is None and not listed_elsewhere:
                index = index.rstrip() + "\n" + entry + "\n"
            elif previous is not None:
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
                    before[dependent] = original
                    changes[dependent] = with_status(original, "stale")
            self.publish(changes, before)
            return dict(result, changed=True)

    def archive(self, id, reason):
        """Retire a page or source card into archive/, with the pages that relied only on it."""
        require(
            isinstance(reason, str) and reason.strip(), "give a reason for archiving"
        )
        day = date.today().isoformat()
        with self.lock:
            config, root, pages, _ = load(self.base)
            require(
                config.get("layout") == "nested", "archiving needs the nested layout"
            )
            require(id in pages, "unknown page id")
            require(pages[id][1]["status"] != "archived", "already archived")
            retire, stale = [id], []
            if pages[id][1]["type"] == "source":
                for key, (_, meta) in pages.items():
                    if meta["type"] == "source" or id not in meta["sources"]:
                        continue
                    if meta["status"] == "archived":
                        continue
                    others = [
                        s
                        for s in meta["sources"]
                        if s != id and pages[s][1]["status"] != "archived"
                    ]
                    (stale if others else retire).append(key)
            archive = root / "archive"
            moves = {
                pages[k][0]: archive / pages[k][0].relative_to(root)
                for k in retire
                if not pages[k][0].is_relative_to(archive)
            }
            texts = {p: p.read_text(encoding="utf-8") for p in root.rglob("*.md")}
            before = dict(texts)
            changes = {}
            stale_paths = {pages[k][0] for k in stale}
            for path, text in texts.items():
                new = moves.get(path, path)
                if path.name == "index.md" and not path.is_relative_to(archive):
                    # Drop index entries that point at retired pages.
                    text = "\n".join(
                        line
                        for line in text.split("\n")
                        if not any(
                            "://" not in m[1]
                            and (path.parent / m[1]).resolve() in moves
                            for m in LINK.finditer(line)
                        )
                    )
                text = relink(text, path, new, moves)
                if path in moves or path == pages[id][0]:
                    note = {"archived": day}
                    if path == pages[id][0]:
                        note["archived_reason"] = reason.strip()
                    else:
                        note["archived_reason"] = f"relied only on {id}"
                    text = with_status(text, "archived", **note)
                elif path in stale_paths and "status: current" in text:
                    text = with_status(text, "stale")
                if new != path:
                    changes[path] = None
                    before.setdefault(new, None)
                if text != texts[path] or new != path:
                    changes[new] = text
            log = root / "log.md"
            changes[log] = (changes.get(log) or texts[log]).rstrip("\n") + (
                f"\n- {day} archive {id}: {reason.strip()}"
                + (f" (also {', '.join(retire[1:])})" if retire[1:] else "")
                + "\n"
            )
            self.publish(changes, before)
            return dict(
                archived=retire,
                stale=[str(pages[k][0].relative_to(root)) for k in stale],
                next="Rewrite each stale page without the archived source, or archive it too.",
            )
