# Walkthrough: a knowledge base from Google Drive

Originals stay in Google Drive. The wiki stores summaries and links. This works the same from Codex, Claude Code, ChatGPT or Claude on the web.

## 1. Create the wiki and point it at a folder

```sh
pustaka new ./team-wiki --name "Team handbook" --drive "https://drive.google.com/drive/folders/YOUR_FOLDER_ID"
```

This writes the folder into `wiki.yaml`:

```yaml
providers:
  local:
    kind: filesystem
    root: ./raw
  drive:
    kind: google-drive
    root: "YOUR_FOLDER_ID"
```

To add Drive to an existing knowledge base, add the `drive` entry by hand.

## 2. Connect Google Drive to your agent

Pustaka never talks to Google itself. Use the Drive connector your agent already has:

- **ChatGPT / Claude web**: enable the Google Drive connector, and connect the [Pustaka MCP server](mcp-server.md) as a custom connector.
- **Codex / Claude Code**: add a Google Drive MCP server or connector, and open the knowledge base folder, which already contains the skill.

## 3. Ingest

> Read the documents in my Drive folder YOUR_FOLDER_ID and ingest them into the team wiki with the `drive` provider. Write one source card per document, then create or update topic and decision pages. Report what you created and anything you skipped.

For each document, the agent records the Drive file id as `source_id`, the document URL as `locator`, and the revision id if the connector provides one.

## 4. Ask questions

> What is our policy on group visits? Answer from the wiki and cite the pages.

The agent reads `index.md` and the relevant pages. It calls Drive only to check exact wording or whether something is still current.

## 5. Keep it current

> The project brief changed. Re-read it, refresh its source card and every page that depends on it, and show me what changed.

Re-ingesting the card marks dependent pages `stale` immediately. They return to `current` once the agent rewrites them.

**Tip:** Drive's "modified" timestamp can stay the same across quick edits. Compare revision ids or the content itself, not timestamps.

## Privacy

A summary can reveal as much as the original. Only ingest documents whose audience matches everyone who can read the wiki. `wiki.yaml` stores folder ids, never tokens. Access always comes from the connector in the agent.
