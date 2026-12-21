# MCP server

The skill needs an agent with file access (Codex, Claude Code). The **MCP server** serves the same knowledge base to agents without file access, such as ChatGPT, Claude on the web, or a custom agent, and to local agents that prefer tools over files.

```text
ChatGPT / Claude web / any MCP client
              │  wiki_index · wiki_search · wiki_read · wiki_ingest · wiki_update
              ▼
   pustaka serve  ──►  one knowledge base folder (Markdown)
```

The server holds no AI model. The connected agent reads originals with its own connectors and does the thinking. The server validates and saves what it sends.

## Tools

| Tool | Access | Purpose |
| --- | --- | --- |
| `wiki_index` | reader | wiki name, providers, `index.md`, and a summary of every page |
| `wiki_search` | reader | keyword search, best match first |
| `wiki_read` | reader | one page as Markdown, with its `etag` |
| `wiki_ingest` | editor | save a source card after reading an original |
| `wiki_update` | editor | save a topic, entity or decision page |
| `wiki_sources` | reader | every source card with provider, link, last checked and the pages using it |
| `wiki_archive` | editor | retire a source or page into the archive, with a reason |

Fields match the [CLI](cli.md). The server sends usage instructions to the client when it connects, so a remote agent knows the retrieve, ingest and update workflow without installing the skill.

## Use it locally (stdio)

Install the `pustaka` command ([INSTALL.md](../INSTALL.md)). The agent starts the server as a subprocess. Leave out `--editor` for read-only access.

**Claude Code**

```sh
claude mcp add team-kb -- pustaka serve -C /abs/team-wiki --editor
```

**Codex**

```sh
codex mcp add team-kb -- pustaka serve -C /abs/team-wiki --editor
```

**Any other client** (JSON config):

```json
{
  "mcpServers": {
    "team-kb": {
      "command": "pustaka",
      "args": ["serve", "-C", "/abs/team-wiki", "--editor"]
    }
  }
}
```

If the client cannot find `pustaka`, use its absolute path (`which pustaka`). The server creates a `.wiki.lock` file in the wiki folder, so it needs write permission there even in read-only mode.

## Test over HTTP on your machine

```sh
export WIKI_READER_TOKEN="$(openssl rand -hex 32)"
export WIKI_EDITOR_TOKEN="$(openssl rand -hex 32)"
pustaka serve -C ../team-wiki --transport streamable-http --editor
```

Connect to `http://127.0.0.1:8000/mcp` with `Authorization: Bearer <token>`. The reader token can never write, even with `--editor`. This mode has no login flow and is for local testing only. **Never expose it publicly.**

## Deploy for ChatGPT or Claude on the web

A hosted chat client needs a public HTTPS URL and OAuth sign-in. This project provides the resource server. You provide hosting and an OAuth identity provider.

1. **Host it.** Run one instance per knowledge base on a persistent, backed-up volume, under a dedicated OS user. Put a TLS reverse proxy in front that forwards `/mcp` and `/.well-known/` to `127.0.0.1:8000` and preserves the `Host` and `Authorization` headers.
2. **Configure OAuth.** In your identity provider, give readers the scope `wiki:read` and editors `wiki:read wiki:write`. Bind tokens to the public resource URL. Pass these settings through your secret manager:

   | Variable | Example |
   | --- | --- |
   | `WIKI_RESOURCE` | `https://wiki.example.org/mcp` |
   | `WIKI_ISSUER` | `https://identity.example.org` |
   | `WIKI_INTROSPECTION` | `https://identity.example.org/oauth/introspect` |
   | `WIKI_CLIENT_ID` | the server's introspection client id |
   | `WIKI_CLIENT_SECRET` | its client secret |

   Tokens are checked by [introspection](https://www.rfc-editor.org/rfc/rfc7662.html). The response must include `active`, `iss`, `aud`, `exp`, `client_id` and `scope`.
3. **Start it** with the HTTP command above, without the local tokens.
4. **Connect it** in [ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) or [Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). On a throwaway wiki, check that `wiki_index` works, a reader write is refused, and an editor write succeeds.

## Good to know

- One process serves one knowledge base. Separate audiences belong in separate wikis and processes, because any reader can read every page.
- No automatic Git commits, sync, deletes or background jobs. Commit the wiki folder yourself if you want history.
- Writes are validated first, then saved file by file with rollback on error. After a crash, run `pustaka check`.
