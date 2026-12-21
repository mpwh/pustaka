# Command-line reference

The `pustaka` command manages one knowledge base. Agents call it through the skill. You can run it yourself.

```sh
uv tool install pustaka   # or: pipx install pustaka
pustaka COMMAND [-C ROOT] [ARGS]
```

`ROOT` is the folder that contains `wiki.yaml`. It defaults to the current folder. Run `pustaka COMMAND --help` for details.

| Command | Does | Example |
| --- | --- | --- |
| `new` | create a knowledge base with skill, `AGENTS.md`, `CLAUDE.md` and `git init` | `pustaka new ./team-wiki --name "Team handbook" --drive <folder URL>` |
| `index` | print `index.md` plus a summary of every page (JSON) | `pustaka index` |
| `search` | keyword search over pages (JSON, best match first); `--archived` includes the archive | `pustaka search "saturday hours"` |
| `read` | print one page and its `etag` (JSON) | `pustaka read planning-a-visit` |
| `ingest` | save a source card from JSON on stdin | see below |
| `update` | save a topic, entity or decision from JSON on stdin | see below |
| `affected` | list pages that cite a source card | `pustaka affected src-group-visits` |
| `sources` | list every source card: where it lives, last checked, used by (JSON) | `pustaka sources` |
| `archive` | retire a source or page into `wiki/archive/`, with pages that relied only on it | `pustaka archive src-q1-plan --reason "Replaced by Q2 plan"` |
| `check` | validate the whole wiki | `pustaka check` → `OK: 4 sources` |
| `serve` | run the MCP server ([details](mcp-server.md)) | `pustaka serve --editor` |
| `update-skill` | refresh the skill copies after upgrading Pustaka | `pustaka update-skill` |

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
}' | pustaka ingest -C ./team-wiki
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
}' | pustaka update -C ./team-wiki
```

`kind` is `topic` (default), `entity` or `decision`. `sources` must list existing source card ids. A link to each source is appended if the body doesn't already have one.

## What every write does

- Adds the page to `wiki/index.md`, or updates its title there, and appends a line to `wiki/log.md`.
- Validates the whole wiki *before* saving. An invalid write changes nothing.
- Refuses to overwrite a page without its current `etag` (`revision conflict: read page and merge`).
- On `ingest` of an existing card: marks every page that cites it `stale` and returns them in `affected`.
- Returns `{"id", "etag", "affected", "changed"}`. A repeated identical write returns `changed: false`.

## Upgrading

```sh
uv tool upgrade pustaka          # or: pipx upgrade pustaka
pustaka update-skill -C ./team-wiki
```
