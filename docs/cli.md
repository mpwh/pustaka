# Command-line reference

`skills/llm-wiki/scripts/wiki.py` manages one knowledge base. Agents call it through the skill. You can run it yourself.

```sh
python skills/llm-wiki/scripts/wiki.py COMMAND ROOT [ARGS]
```

`ROOT` is the folder that contains `wiki.yaml`. Requires Python 3.10+ with `skills/llm-wiki/scripts/requirements.txt` installed.

| Command | Does | Example |
| --- | --- | --- |
| `init` | create a new knowledge base | `wiki.py init ./team-wiki --name "Team handbook"` |
| `index` | print `index.md` plus a summary of every page (JSON) | `wiki.py index ./team-wiki` |
| `search` | keyword search over pages (JSON, best match first) | `wiki.py search ./team-wiki "saturday hours"` |
| `read` | print one page and its `etag` (JSON) | `wiki.py read ./team-wiki planning-a-visit` |
| `ingest` | save a source card from JSON on stdin | see below |
| `update` | save a topic, entity or decision from JSON on stdin | see below |
| `affected` | list pages that cite a source card | `wiki.py affected ./team-wiki src-group-visits` |
| `check` | validate the whole wiki | `wiki.py check ./team-wiki` → `OK: 4 sources` |

## `ingest`: save a source card

```sh
echo '{
  "id": "src-bikes",
  "title": "Bicycle parking",
  "provider": "local",
  "source_id": "bikes.md",
  "locator": "bikes.md",
  "revision": null,
  "body": "## Summary\n\nBikes can park in the north lot."
}' | python skills/llm-wiki/scripts/wiki.py ingest ./team-wiki
```

| Field | Meaning |
| --- | --- |
| `id` | lowercase-kebab id, conventionally `src-…`; keep it stable |
| `title`, `body` | heading and Markdown content (no frontmatter) |
| `provider` | an alias from `wiki.yaml` |
| `source_id` | stable id in that provider: relative path, Drive file id… |
| `locator` | path or URL to open the original |
| `revision` | optional content hash or provider revision |
| `etag` | required when replacing an existing card; get it from `read` |

## `update`: save a knowledge page

```sh
echo '{
  "id": "cycling",
  "kind": "topic",
  "title": "Cycling to Harbor",
  "sources": ["src-bikes"],
  "body": "Use the north lot for bicycles."
}' | python skills/llm-wiki/scripts/wiki.py update ./team-wiki
```

`kind` is `topic` (default), `entity` or `decision`. `sources` must list existing source card ids. A link to each source is appended if the body doesn't already have one.

## What every write does

- Adds the page to `wiki/index.md`, or updates its title there, and appends a line to `wiki/log.md`.
- Validates the whole wiki *before* saving. An invalid write changes nothing.
- Refuses to overwrite a page without its current `etag` (`revision conflict: read page and merge`).
- On `ingest` of an existing card: marks every page that cites it `stale` and returns them in `affected`.
- Returns `{"id", "etag", "affected", "changed"}`. A repeated identical write returns `changed: false`.
