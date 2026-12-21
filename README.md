# Pustaka

*Pustaka* (Indonesian): a library, a collection of references.

**A Markdown knowledge base that AI agents build, keep up to date, and read, while your original documents stay where they are.**

Point it at your notes, a Google Drive folder, or both. An agent reads each document once and writes a short summary with a link back to the original. It then combines those summaries into pages that answer real questions. From then on, Codex, Claude Code, ChatGPT, Claude, or any MCP client reads the small wiki first and opens an original only when it needs to.

[Install](INSTALL.md) · [Pustaka Cloud](docs/cloud.md) · [How it works](docs/how-it-works.md) · [Examples](examples) · [CLI](docs/cli.md) · [MCP server](docs/mcp-server.md) · [Google Drive walkthrough](docs/google-drive.md)

---

## Why

| Without it | With Pustaka |
| --- | --- |
| The agent re-reads dozens of documents for every question. | It reads one index and a page or two. |
| Every tool keeps its own memory: Codex, Claude, ChatGPT… | One shared knowledge base, plain Markdown in a folder or Git repo. |
| Moving everything into a new app or a vector database. | Originals stay in Drive or wherever they are. The wiki only points to them. |
| Answers quietly go out of date when a document changes. | Pages that depend on a changed document are flagged `stale` until updated. |
| Knowledge for different teams gets mixed together. | One folder or repo per knowledge base, created with one command. |

## How it works

```text
  ORIGINALS (never modified)          THE WIKI (Markdown, written by agents)
  raw/*.md, Google Drive, …    ──►    sources/    one summary card per original
                                      topics/     answers that combine sources
                                      decisions/  what was decided and why
                                      index.md    ◄── every agent starts here
```

An agent does four jobs:

1. **Retrieve.** Read `index.md`, then only the relevant pages. Open the original only for exact wording or fresh data.
2. **Ingest.** Read a new document, write its source card, then create or extend the pages it informs.
3. **Update.** When a document changes, refresh its card. Dependent pages are marked `stale` until the agent rewrites them.
4. **Manage sources.** Audit the source list against the originals, then retire what is no longer relevant to an archive, with a reason. Nothing is deleted. [How sources are managed →](docs/how-it-works.md#the-life-of-a-source)

The agent you already use does the reading and writing. This project supplies the conventions and the tooling that keeps them honest: validation, links, staleness tracking, and conflict-safe writes. No database, embeddings, or extra API key. [More detail →](docs/how-it-works.md)

## Quick start

### Let your agent install it (recommended)

Paste this into Claude Code or Codex:

> Install Pustaka and set up a knowledge base for my documents by following https://github.com/mpwh/pustaka/blob/main/INSTALL.md

The agent installs the `pustaka` command, asks for a name and your Google Drive folder, creates the knowledge base, ingests the first documents, and commits the result. [INSTALL.md](INSTALL.md) lists every step it follows.

### Or do it yourself

Requires Python 3.10+ and Git.

```sh
uv tool install pustaka      # or: pipx install pustaka
pustaka new ~/team-kb --name "Team handbook" --drive "https://drive.google.com/drive/folders/…"
cd ~/team-kb && claude                                   # or: codex
```

Then ask:

> Ingest the documents in our Google Drive folder into this knowledge base.
>
> What did we decide about Saturday hours? Cite the pages.
>
> The project brief changed in Drive. Update the wiki.

`pustaka new` creates a folder that any agent can work in right away:

```text
team-kb/
├── wiki.yaml                  # name + where originals live (Google Drive, raw/)
├── AGENTS.md, CLAUDE.md       # tell Codex and Claude Code how to use it
├── .claude/skills/pustaka/    # the skill, for Claude Code
├── .agents/skills/pustaka/    # the skill, for Codex
├── raw/                       # optional local originals
└── wiki/                      # written by agents: index, sources, topics, decisions
```

Push it to a private Git repo, and teammates who clone it get the same knowledge and the same instructions. Use one knowledge base per audience, because anyone who can read it can read every page.

## Two ways to run Pustaka

| | **Self-managed** | **[Pustaka Cloud](docs/cloud.md)** (beta) |
| --- | --- | --- |
| For | people with a computer or VM who want full control | people who just want it to work |
| Setup | `uv tool install pustaka` | add `https://pustaka.panduhartanto.com/mcp` as a connector, sign in with GitHub |
| You use it from | Claude Code, Codex, any local MCP client | Claude, ChatGPT and other web apps, through one MCP connector |
| Your knowledge lives in | your folder or repo | a private GitHub repo you own; every change is committed as you |

## Use it as an MCP server

`pustaka serve` exposes one knowledge base through five tools: `wiki_index`, `wiki_search`, `wiki_read`, `wiki_ingest` and `wiki_update`. Any MCP client can use it. For example, to make your knowledge base readable from every Claude Code project:

```sh
claude mcp add --scope user team-kb -- pustaka serve -C ~/team-kb
```

Add `--editor` to allow writes. HTTP and OAuth for remote clients: [docs/mcp-server.md](docs/mcp-server.md).

## Try the examples

```sh
git clone https://github.com/mpwh/pustaka.git && cp -R pustaka/examples/01-local-notes /tmp/harbor
pustaka check    -C /tmp/harbor                     # OK: 4 sources
pustaka search   -C /tmp/harbor "group saturday"    # best matches first
pustaka affected -C /tmp/harbor src-group-visits    # topics/planning-a-visit.md
```

Then open [`examples/01-local-notes/wiki/index.md`](examples/01-local-notes/wiki/index.md) and follow the links, the way an agent would.

## What's in this repo

```text
pustaka/
├── INSTALL.md           step-by-step instructions written for AI agents
├── src/pustaka/         the `pustaka` command: core library, CLI, MCP server
├── skills/pustaka/      the Agent Skill (bundled into the package, copied by `pustaka new`)
│   ├── SKILL.md         entry point the agent reads first
│   ├── references/      step-by-step guides: retrieve, ingest, update, format, providers
│   └── assets/          page templates + the starter knowledge base
├── examples/            three sample knowledge bases (local, Google Drive, mixed)
├── docs/                guides for people
└── tests/               CLI, core and MCP integration tests
```

## Documentation

| I want to… | Read |
| --- | --- |
| have my agent set everything up | [INSTALL.md](INSTALL.md) |
| set up a knowledge base, in Bahasa Indonesia | [Panduan setup](docs/setup-guide.id.md) |
| understand the concepts and file format | [How it works](docs/how-it-works.md) |
| see finished knowledge bases | [Examples](examples) |
| run commands myself | [CLI reference](docs/cli.md) |
| use Pustaka from Claude or ChatGPT without installing anything | [Pustaka Cloud](docs/cloud.md) |
| connect ChatGPT, Claude, or another MCP client to my own server | [MCP server](docs/mcp-server.md) |
| build a wiki from Google Drive | [Google Drive walkthrough](docs/google-drive.md) |
| see exactly what the agent is told | [SKILL.md](skills/pustaka/SKILL.md) and [references](skills/pustaka/references) |

## Status

Early, but working end to end:

- ✅ One-line install, `pustaka new` scaffolding, and a skill for Codex and Claude Code
- ✅ Local Markdown originals, Google Drive originals (tested live through a Drive connector), and both in one wiki
- ✅ MCP server over stdio and HTTP, with reader/editor permissions and OAuth token checks
- ✅ Staleness tracking and conflict-safe concurrent writes
- 🧪 Pustaka Cloud (beta): hosted MCP with GitHub sign-in, tested end to end against GitHub; Claude and ChatGPT connector testing in progress

Not planned for now: vector search, embeddings, or a web UI.

## Development

```sh
git clone https://github.com/mpwh/pustaka.git && cd pustaka
python3 -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m unittest discover -s tests -v
```

The tests use temporary folders and local MCP servers. No cloud accounts.

## Credits

Pustaka builds on Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) idea: let the LLM maintain a persistent, interlinked Markdown wiki instead of re-reading raw documents every time.

## License

[MIT](LICENSE)
