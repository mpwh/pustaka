# How LLM Wiki works

## The idea in one paragraph

Your documents stay where they are: a folder of notes, Google Drive, another repo. An AI agent reads each document once and writes a short **source card**: what the document says, and where to find it. Then it writes **knowledge pages** that combine several sources into answers. Later, any agent reads the small wiki first and opens an original only when it needs exact wording or fresh data. This follows Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) pattern.

```text
  ORIGINALS (unchanged)            WIKI (Markdown, written by agents)
  ─────────────────────            ──────────────────────────────────
  raw/opening-hours.md   ──┐
  raw/group-visits.md    ──┼──►  sources/  one card per original
  Google Doc "brief"     ──┘         │       summary + link back
                                     ▼
                                 topics/ entities/ decisions/
                                     │       synthesized knowledge
                                     ▼
                                 index.md   ◄── every agent starts here
                                 log.md         what changed, when
```

## Three jobs

| Job | When | What the agent does |
| --- | --- | --- |
| **Retrieve** | answering a question | Read `index.md`, then the one or two relevant pages. Open the original only for exact wording, high-stakes facts, or stale pages. |
| **Ingest** | a new document arrives | Read the original, write its source card, create or extend the knowledge pages it affects. |
| **Update** | a document changed | Refresh its source card. Pages that cite it are marked `stale` automatically until the agent rewrites them. |

The skill describes each job step by step: [retrieve](../skills/llm-wiki/references/retrieve.md), [ingest](../skills/llm-wiki/references/ingest.md), [update](../skills/llm-wiki/references/update.md).

## Anatomy of a knowledge base

```text
my-wiki/
├── wiki.yaml      # name + "providers": where originals live
├── raw/           # optional: local originals (never validated or edited)
└── wiki/
    ├── index.md
    ├── log.md
    ├── sources/   # source cards
    ├── topics/    # explanations that combine sources
    ├── entities/  # people, teams, products, places
    └── decisions/ # what was decided, by whom, when, why
```

Folders are created as needed. A small wiki may have only `sources/` and `topics/`.

### `wiki.yaml`

```yaml
version: 1
name: Team handbook
layout: nested
providers:
  local:                 # alias used by source cards
    kind: filesystem
    root: ./raw
  drive:
    kind: google-drive
    root: "1AbC...folder-id"
```

A provider is a label for a location. **It is not a credential.** Access always comes from the agent's own connector, such as Google Drive in ChatGPT or Claude.

### A source card

```markdown
---
id: src-group-visits
type: source
provider: local            # which provider in wiki.yaml
source_id: group-visits.md # stable id inside that provider (Drive file id, path…)
locator: group-visits.md   # where a human or agent opens it (path or URL)
revision: sha256:…         # content hash or Drive revision; null if unknown
checked: '2026-12-20'      # when the original was last read
status: current            # current | stale | unavailable
---

# Group visits notice

## Summary
## Key facts
```

### A knowledge page

```markdown
---
id: planning-a-visit
type: topic                # topic | entity | decision
sources: [src-opening-hours, src-group-visits]
updated: '2026-12-20'
status: current            # current | stale | disputed
---

# Planning a visit

…every claim links to the source card it came from…
```

The complete rules are in [the format reference](../skills/llm-wiki/references/format.md).

## What keeps it honest

- **Validation.** `wiki.py check` rejects broken links, duplicate ids, unknown providers, pages that cite missing sources, and pages that `index.md` cannot reach.
- **Staleness.** Re-ingesting a changed source marks every page that cites it `stale` in the same write.
- **No lost edits.** Each read returns an `etag`. A write must send the current etag, so two agents can't overwrite each other.
- **Originals are read-only.** Neither the CLI nor the server writes to `raw/` or to any connector.

## What it deliberately doesn't do

No vector database, embeddings, background sync, scheduled crawls, or extra LLM API key. The agent you already use does the reading and writing. These tools only store, validate and serve Markdown. Search is plain keyword matching over a small wiki, which is enough because the index already routes the agent.
