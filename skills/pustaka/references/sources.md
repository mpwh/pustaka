# Manage sources

Many documents flow into a knowledge base over time. Some change, some disappear, and some stop mattering. The user decides what stays. You keep the source list accurate and report what you find.

## See every source

- Run `pustaka sources`, or call `wiki_sources` over MCP. It returns every source card with its provider, document id, locator, revision, last checked date, status, and the pages that use it.
- For humans, `wiki/sources/index.md` shows the same list as a table. Pustaka regenerates this file on every write, so never edit it by hand.

## Audit (when asked to "check", "audit" or "clean up" sources)

1. Read the source list.
2. List the originals within each provider's configured root. For Google Drive, list the folder from `wiki.yaml` with the connector. For local files, list `raw/`. Follow any scope rules in `AGENTS.md`.
3. Compare by provider alias and `source_id`. Use `locator` and title only as hints.
4. Report three lists:
   - **New:** originals with no card.
   - **Changed:** the revision or content differs from the card.
   - **Missing:** the original was deleted, moved out of scope, or is no longer accessible.

   A permission error means unknown, not deleted. Report it, and do not archive the source.
5. **Ask before acting.** Then ingest new originals, re-ingest changed ones ([update](update.md)), and archive the ones the user wants retired.

## Retire a source

```sh
pustaka archive src-q1-plan --reason "Replaced by the Q2 plan"
```

Over MCP, call `wiki_archive(id, reason)`. Always give a reason the user agrees with. Archiving does this in one write:

- It moves the card to `wiki/archive/` with `status: archived`, the date, and the reason.
- It also moves pages that relied **only** on this source, with the reason "relied only on …".
- It marks pages that also cite other sources `stale` and returns them. Rewrite each one without the retired source, or archive it too if nothing useful remains.
- It fixes links and lists everything retired in `wiki/archive/index.md`.

Nothing is deleted. Git history and the archive keep the past.

You can also archive a single topic, entity or decision page that is no longer relevant, with `pustaka archive <page-id> --reason …`.

## Use the archive

Archived pages are hidden from `index` and `search` by default. When the user asks about the past (*"what did we decide before?"*, *"what was the old price?"*), search with `--archived` (or `include_archived: true`) and say that the answer comes from archived material.

## Scope rules

Write the user's standing rules about sources in the knowledge base's `AGENTS.md`, under **Scope**. For example:

- Only the "Strategy" and "Finance" subfolders.
- Ignore files whose names start with DRAFT.
- Archive meeting notes after 12 months.

Follow these rules during ingest and audit. Ask before changing them.
