# Example 2: Google Drive

The original is a Google Doc. **The wiki does not copy it.** It stores a short [source card](wiki/sources/src-project-brief.md) with a summary, the document's id and its URL, plus a [topic page](wiki/topics/planning-a-visit.md) built from it.

```yaml
# wiki.yaml
providers:
  drive:
    kind: google-drive
    root: "EXAMPLE_FOLDER_ID"
```

The ids here are placeholders, so the link in the source card does not open anything.

## Use it with your own Drive

1. Copy this folder and put your real folder id in `wiki.yaml`. The id is the last part of the folder URL: `drive.google.com/drive/folders/<id>`.
2. Connect Google Drive in your agent: a connector in ChatGPT or Claude, or an MCP server in Codex or Claude Code.
3. Ask:

> Read the project brief in my Drive folder and ingest it into this wiki. Then update the "Planning a visit" page.

Answering questions later needs no Drive access. The agent opens the original only to check exact wording or confirm that something is still current.

Full walkthrough: [docs/google-drive.md](../../docs/google-drive.md).
