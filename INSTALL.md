# Install Pustaka (instructions for AI agents)

You are an AI agent (Claude Code, Codex or similar) and the user asked you to set up Pustaka. Follow these steps in order. Ask the user only where a step says **Ask**.

## 1. Install the `pustaka` command

Check whether it is already installed:

```sh
pustaka --version
```

If not, use the first installer that exists on this machine:

```sh
uv tool install git+https://github.com/mpwh/pustaka      # if `uv` exists
pipx install git+https://github.com/mpwh/pustaka         # else if `pipx` exists
python3 -m pip install --user git+https://github.com/mpwh/pustaka   # else
```

Pustaka needs Python 3.10 or newer and `git`. Run `pustaka --version` again. If the shell cannot find the command, add the installer's bin folder to `PATH`. That folder is usually `~/.local/bin`. Tell the user what you changed.

## 2. Create the knowledge base

**Ask** the user for:
- a name (for example "Elevance")
- where to create it (default: `~/<name>-kb`)
- the Google Drive folder link, if the originals are in Drive (optional)

```sh
pustaka new ~/elevance-kb --name "Elevance" --drive "https://drive.google.com/drive/folders/…"
```

This creates the folder and runs `git init`. It also installs the Pustaka skill for Claude Code (`.claude/skills/pustaka`) and Codex (`.agents/skills/pustaka`) and writes `AGENTS.md` and `CLAUDE.md`. Never run it on a folder that already exists.

## 3. Check access to the originals

- **Google Drive:** confirm that you have a Google Drive tool in this session, for example by listing your MCP tools. If you do not, tell the user to enable the Google Drive connector, at claude.ai → Settings → Connectors for Claude Code, then start a new session. Do not continue to step 4 without it.
- **Local files:** the user can put Markdown files in `raw/` inside the knowledge base.

## 4. First ingest

Work from inside the knowledge base folder and follow the `pustaka` skill (`.claude/skills/pustaka/SKILL.md` or `.agents/skills/pustaka/SKILL.md`). In short:

1. List the documents in the Drive folder. Process at most 10 per batch.
2. For each document, read it and save a source card with `pustaka ingest`.
3. Create or update topic, entity and decision pages with `pustaka update`.
4. Run `pustaka check`.

Report what you created and what you skipped. **Ask** before starting the next batch.

## 5. Save to Git

```sh
cd ~/elevance-kb
git add -A && git commit -m "Pustaka: first ingest"
```

**Ask** before you create a remote repository. If the user agrees, create a **private** one:

```sh
gh repo create elevance-kb --private --source . --push
```

Summaries can reveal as much as the originals. Only share the repository with people who may read the original documents.

## 6. Optional: make it available from every project

**Ask** first. This registers the knowledge base as a read-only MCP server for all of the user's projects:

```sh
claude mcp add --scope user elevance-kb -- pustaka serve -C ~/elevance-kb   # Claude Code
codex mcp add elevance-kb -- pustaka serve -C ~/elevance-kb                 # Codex
```

Use the absolute path to the folder, and to `pustaka` if it is not on `PATH`.

## Done

Tell the user:
- where the knowledge base is, and its remote URL if you created one
- how many documents you ingested and which pages you created
- how to use it: open the folder in Claude Code or Codex and ask questions. When documents change in Drive, ask the agent to update the wiki.
