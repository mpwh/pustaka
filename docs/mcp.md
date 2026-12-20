# Serve one wiki

Install mcp/requirements.txt in a virtual environment. Keep the checkout and one persistent wiki directory accessible to the process. Use a separate process, authorization audience and directory per organization. Leave off `--editor` to deny all writes. Readers can see every indexed page.

## Local stdio

Set your client's command to the absolute path of the virtual environment's Python executable. Supply these arguments with your own paths.

```json
["/absolute/llm-wiki/mcp/server.py", "/absolute/team-wiki", "--editor"]
```

The client starts the process. The local user controls its access. No OAuth service is needed. The service uses a lock file in the wiki root, so even reader processes require permission to create that lock.

## Local HTTP test

```sh
export WIKI_READER_TOKEN="$(openssl rand -hex 32)"
export WIKI_EDITOR_TOKEN="$(openssl rand -hex 32)"
.venv/bin/python mcp/server.py ../team-wiki --transport streamable-http --editor
```

Use a client that accepts an Authorization bearer header at http://127.0.0.1:8000/mcp. Keep tokens out of logs and Git. Set either or both tokens. A reader token cannot write even with --editor. This test mode has no OAuth login flow. Never expose it publicly.

## Remote HTTP deployment

A hosted chat client needs a reachable HTTPS endpoint, a compatible OAuth authorization server and a client account with custom tool access. This project implements the resource server. It does not host a sign-in page or provision cloud infrastructure.

1. Provide a persistent volume for the wiki. Back it up. Run one instance as a dedicated OS user. Use a TLS reverse proxy to forward /mcp and /.well-known/ paths to 127.0.0.1:8000, preserving the public Host and Authorization headers. Restrict network access to the local listener.
2. Configure an authorization server with client registration compatible with your chosen client. Grant wiki:read for all readers and both wiki:read and wiki:write for editors. Bind tokens to the exact public resource URL. Supply the following environment variables through your deployment secret manager.

| Variable | Example or meaning |
| --- | --- |
| WIKI_RESOURCE | https://wiki.example.org/mcp |
| WIKI_ISSUER | https://identity.example.org |
| WIKI_INTROSPECTION | https://identity.example.org/oauth/introspect |
| WIKI_CLIENT_ID | Resource server's introspection client id |
| WIKI_CLIENT_SECRET | Its confidential client credential |

3. Start the same HTTP command with these settings and no local tokens. The verifier uses HTTPS POST with HTTP Basic client authentication. The [introspection response](https://www.rfc-editor.org/rfc/rfc7662.html) must include active, iss, aud, exp, client_id and a space-separated scope. Verify the issuer, audience and permissions with test accounts before adding real data.
4. Register the HTTPS URL in [ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) or [Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). Test wiki_index, a denied reader write and an editor write in a disposable wiki. See [MCP authorization](https://modelcontextprotocol.io/specification/latest/basic/authorization).

## Google Drive walkthrough

Add a provider under providers in wiki.yaml. Replace the placeholder with your authorized folder id.

```yaml
  drive:
    kind: google-drive
    root: "YOUR_FOLDER_ID"
```

Connect Google Drive separately in the agent interface. Provide the authorized folder or document link in your prompt. Provider entries identify sources and do not enforce upstream permissions. Only approve transfers to an appropriate audience.

> Read this Google Doc through Drive. Use wiki_index and wiki_search to check the drive provider and existing cards. Ingest a source summary and synthesize the visitor policy. Preserve the original. Report page ids and any gaps.

> We have seven visitors on Saturday. What do we need to arrange? Cite the wiki and check the original only if needed.

> The opening time changed. Re-read the original, refresh its card and every affected guide, and show what changed.

Drive timestamps can be unchanged across fast edits. Prefer a revision id or content hash and verify changed content directly. The server stores the supplied revision as opaque metadata.

## Tools and persistence

- wiki_index lists available providers and pages. wiki_search ranks plain text matches. wiki_read takes a page id and returns Markdown with its etag.
- wiki_ingest saves one source card. wiki_update saves one synthesized page. Use [the same fields as the CLI](../skills/llm-wiki/references/ingest.md). Each replacement requires the current wiki etag. Read, merge and retry after a conflict.
- Each write checks the proposed wiki graph, replaces changed files atomically per file, and attempts rollback on errors. The lock coordinates cooperating processes on the same filesystem. A crash can interrupt a multi-file edit. Run check and restore from backup if needed.
- No automatic Git commits, sync, deletion or background jobs. Search and validation scan Markdown files locally. The link checker covers inline relative .md links without spaces.
