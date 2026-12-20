# Ingest and update

1. Identify the authorized input, audience and destination. Use [provider operations](providers.md) for originals. For a new original document, use an explicitly requested writable destination, confirm creation, then ingest the resulting reference. Wiki edits alone never authorize writes to originals.
2. Match by provider alias and source_id across sources/. Reuse the existing card. Skip an unchanged known revision unless repairing incomplete work. With unknown revision compare actual content before deciding. Never infer identity from title alone.
3. Read the original, record its revision and summarize only relevant evidence using the [source template](../assets/source.md). Preserve section references, dates and qualifications. If inaccessible during a refresh, retain prior evidence and flag affected claims as unverified. If available, check the revision again before saving.
4. Find affected pages by source id and search for related concepts. Merge into existing pages where useful. Create a [knowledge page](../assets/page.md) when a distinct subject warrants it. Combine multiple sources, attribute specific claims with relative links and separate interpretation from fact. Preserve human edits. Surface conflicting accounts with dates and mark disputed claims. Revisit conclusions when evidence disappears.
5. Update the smallest relevant index and its parent links. Append a dated log entry identifying changed pages and unresolved issues. Recheck for concurrent edits before saving. On conflict, reconcile against the latest content or report the conflict. Do not overwrite another writer.
6. Run the helper and review the diff. Without the helper manually verify ids, links, provider scope, dates and provenance.

    python3 <skill>/scripts/wiki.py affected <wiki> <source-page-id>
    python3 <skill>/scripts/wiki.py check <wiki>

Use affected before editing to find dependent pages. Fix failures introduced by the change. Report partial ingestion, skipped items and remaining issues. Keep commits and pushes within the requested scope.

## Editing through the shared core

Use [ingest payloads](ingest.md) for both local and remote edits. Read the current page with read or wiki_read and pass the returned etag with a complete replacement title and body, excluding YAML and the top heading. Never use the original's revision as the wiki etag. When a source card changes, current dependent pages are marked stale. The write result lists affected page paths. Read their new etags after ingestion. Use the index to resolve their ids. Recheck each and update its synthesis or flag stale or disputed evidence. A failed etag means read again and merge. Repeating the same successful payload with a fresh etag on the same day makes no duplicate entry.
