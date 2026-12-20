# Ingest an original

Work inside one authorized wiki. Read the [provider contract](providers.md) and [format](format.md). Use the configured connector or read the original locally. The helper and MCP server accept agent-written Markdown. They never download the original.

1. For local files resolve the path relative to the configured provider root. Use a normalized relative path for both source_id and locator. Hash the original bytes with SHA-256. For Google Drive, verify folder scope, read the Google Doc with the existing connector, use the stable file id and a clean document URL. A revision id or content hash is stronger evidence of change than a timestamp. Use null when unknown. Never store OAuth tokens or signed URLs.
2. Run index or search for the id. Read any existing card and preserve its id. For a revision follow [update](update.md). If a folder is large, process bounded batches and report unread files.
3. Save a concise summary with section references and qualifications. Use a JSON object on stdin for the local CLI or the same fields in wiki_ingest. Omit etag when creating. Example for the default local provider:

    {"id":"src-hours","provider":"local","source_id":"hours.md","locator":"hours.md","title":"Hours","body":"Saturday opening is 11:00 according to Visitor policy."}

4. Find related pages and synthesize the evidence. Use update or wiki_update for each distinct topic, entity or decision. Attribute specific claims. Source links are appended automatically if absent.

    {"id":"visit","kind":"topic","title":"Planning a visit","body":"Arrive from 11:00 on Saturday. Closing time is unknown.","sources":["src-hours"]}

5. Check results. Each write updates the root index and log. Keep the original unchanged. If a subsequent page fails, report what was saved and retry only unfinished work.
