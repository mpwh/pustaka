# Pustaka

*Pustaka* (Indonesian): a library, a collection of references.

**A Markdown knowledge base that AI agents build, keep up to date, and read, while your original documents stay where they are.**

Point it at your notes, a Google Drive folder, or both. An agent reads each document once and writes a short summary with a link back to the original. It then combines those summaries into pages that answer real questions. From then on, Codex, Claude Code, ChatGPT, Claude, or any MCP client reads the small wiki first and opens an original only when it needs to.

[How it works](docs/how-it-works.md) · [Examples](examples) · [CLI](docs/cli.md) · [MCP server](docs/mcp-server.md) · [Google Drive walkthrough](docs/google-drive.md)

---

## Why

| Without it | With Pustaka |
| --- | --- |
| The agent re-reads dozens of documents for every question. | It reads one index and a page or two. |
| Every tool keeps its own memory: Codex, Claude, ChatGPT… | One shared knowledge base, plain Markdown in a folder or Git repo. |
| Moving everything into a new app or a vector database. | Originals stay in Drive or wherever they are. The wiki only points to them. |
| Answers quietly go out of date when a document changes. | Pages that depend on a changed document are flagged `stale` until updated. |
| Knowledge for different teams gets mixed together. | One folder per knowledge base. Install the skill once and use it everywhere. |

## How it works

```text
  ORIGINALS (never modified)          THE WIKI (Markdown, written by agents)
  raw/*.md, Google Drive, …    ──►    sources/    one summary card per original
                                      topics/     answers that combine sources
                                      decisions/  what was decided and why
                                      index.md    ◄── every agent starts here
```

An agent does three jobs:

1. **Retrieve.** Read `index.md`, then only the relevant pages. Open the original only for exact wording or fresh data.
2. **Ingest.** Read a new document, write its source card, then create or extend the pages it informs.
3. **Update.** When a document changes, refresh its card. Dependent pages are marked `stale` until the agent rewrites them.

The agent you already use does the reading and writing. This project supplies the conventions and the tooling that keeps them honest: validation, links, staleness tracking, and conflict-safe writes. No database, embeddings, or extra API key. [More detail →](docs/how-it-works.md)

## Quick start

Requires Python 3.10+. No accounts needed.

```sh
git clone https://github.com/mpwh/pustaka.git && cd pustaka
python3 -m venv .venv && . .venv/bin/activate
pip install -r server/requirements.txt          # CLI + MCP server dependencies

cp -R examples/01-local-notes /tmp/harbor       # work on a copy of an example
python skills/pustaka/scripts/wiki.py check  /tmp/harbor                     # OK: 4 sources
python skills/pustaka/scripts/wiki.py search /tmp/harbor "group saturday"    # best matches first
python skills/pustaka/scripts/wiki.py affected /tmp/harbor src-group-visits  # topics/planning-a-visit.md
```

Then open [`examples/01-local-notes/wiki/index.md`](examples/01-local-notes/wiki/index.md) and follow the links, the way an agent would.

## Use it from Codex or Claude Code

The **skill** teaches the agent the three jobs and gives it the `wiki.py` tool.

```sh
pip install -r skills/pustaka/scripts/requirements.txt   # in the Python your agent runs

cp -R skills/pustaka ~/.claude/skills/                   # Claude Code
cp -R skills/pustaka ~/.agents/skills/                   # Codex
```

To install it for one project only, copy it to `.claude/skills/` or `.agents/skills/` inside that project. Start a new session, then invoke it with `/pustaka` in Claude Code or `$pustaka` in Codex, or just ask:

> Create a knowledge base in ./team-wiki and ingest the Markdown files in ./team-wiki/raw.
>
> Using the team wiki, what did we decide about Saturday hours? Cite the pages.
>
> raw/group-visits.md changed. Update the wiki.

## Use it from ChatGPT, Claude, or any MCP client

The **MCP server** serves one knowledge base through five tools: `wiki_index`, `wiki_search`, `wiki_read`, `wiki_ingest`, and `wiki_update`. Agents without file access can then read the wiki and write to it as well. It works with any MCP client. Add it to Claude Code, for example:

```sh
claude mcp add pustaka -- "$PWD/.venv/bin/python" "$PWD/server/mcp_server.py" /abs/path/to/team-wiki --editor
```

Combine it with your agent's Google Drive connector, and you can say *"read this Google Doc and add it to our wiki"* from a chat window. Local setup, HTTP, and OAuth deployment: [docs/mcp-server.md](docs/mcp-server.md).

## Start your own knowledge base

```sh
python skills/pustaka/scripts/wiki.py init ./team-wiki --name "Team handbook"
```

```text
team-wiki/
├── wiki.yaml        # name + where originals live (edit this)
├── raw/             # drop local Markdown originals here
└── wiki/
    ├── index.md     # filled in by the agent
    └── log.md
```

Keep a local `raw/` folder, add a Google Drive folder in `wiki.yaml`, or use both ([Drive walkthrough](docs/google-drive.md)). Keep the knowledge base in its own folder or Git repo, separate from this project. Use one knowledge base per audience, because anyone who can read it can read every page.

## What's in this repo

```text
pustaka/
├── skills/pustaka/     The Agent Skill. Copy this folder into your agent.
│   ├── SKILL.md         entry point the agent reads first
│   ├── references/      step-by-step guides: retrieve, ingest, update, format, providers
│   ├── assets/          page templates + the starter knowledge base used by `init`
│   └── scripts/         wiki.py (CLI) and wiki_core (the shared Python library)
├── server/              MCP server, built on the same wiki_core
├── examples/            three sample knowledge bases (local, Google Drive, mixed)
├── docs/                guides for people
└── tests/               CLI, core and MCP integration tests
```

`skills/pustaka/` follows the standard Agent Skills layout, and both Codex and Claude Code load it as-is. The Python core lives inside the skill so a copied skill works on its own. The server imports the same code, so both paths follow the same rules.

## Documentation

| I want to… | Read |
| --- | --- |
| set up a knowledge base from scratch (Bahasa Indonesia) | [Panduan setup](docs/setup-guide.id.md) |
| understand the concepts and file format | [How it works](docs/how-it-works.md) |
| see finished knowledge bases | [Examples](examples) |
| run commands myself | [CLI reference](docs/cli.md) |
| connect ChatGPT, Claude, or another MCP client | [MCP server](docs/mcp-server.md) |
| build a wiki from Google Drive | [Google Drive walkthrough](docs/google-drive.md) |
| see exactly what the agent is told | [SKILL.md](skills/pustaka/SKILL.md) and [references](skills/pustaka/references) |

## Status

Early, but working end to end:

- ✅ Skill for Codex and Claude Code, CLI, and file format with validation
- ✅ Local Markdown originals, Google Drive originals (tested live through a Drive connector), and both in one wiki
- ✅ MCP server over stdio and HTTP, with reader/editor permissions and OAuth token checks
- ✅ Staleness tracking and conflict-safe concurrent writes
- ⏳ Not yet tested: a public HTTPS deployment connected to ChatGPT or Claude on the web

Not planned for now: vector search, background sync, a web UI, or a hosted service.

## Development

```sh
pip install -r server/requirements.txt
python -m unittest discover -s tests -v
```

The tests use temporary folders and local MCP servers. No cloud accounts.

## Credits

Pustaka builds on Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) idea: let the LLM maintain a persistent, interlinked Markdown wiki instead of re-reading raw documents every time.

License: not chosen yet. The repository is private.
