# Pustaka Cloud

Pustaka Cloud is the no-install way to use Pustaka. Add one connector to Claude or ChatGPT and sign in with GitHub. Your assistant can then create, fill and read knowledge bases. Each knowledge base is a private GitHub repo **you own**. The service commits and pushes to it as you.

```text
Claude / ChatGPT
  ├─ Google Drive connector ──────── reads your original documents
  └─ Pustaka connector (…/mcp) ──── reads and writes the knowledge base
                                        │  sign in with GitHub
                                        ▼
                         your private repo, e.g. you/elevance-kb
```

The service runs no AI model. Your assistant does the reading and writing, and Pustaka validates, stores and versions the result.

## Use it

1. **Add the connector.**
   - **Claude:** Settings → Connectors → *Add custom connector*. Paste `https://pustaka.panduhartanto.com/mcp`.
   - **ChatGPT:** Settings → Apps & Connectors, with developer mode on → *Create*. Paste the same URL.
2. **Sign in with GitHub** when asked. Pustaka needs the `repo` scope so it can create and update your knowledge base repos.
3. **Also enable the Google Drive connector** if your documents are in Drive.
4. **Ask:**

> Create a Pustaka knowledge base called elevance-kb for "Elevance", with originals in this Drive folder: https://drive.google.com/drive/folders/…

> Ingest the documents in that Drive folder into elevance-kb, 10 at a time.

> Using Pustaka elevance-kb, what did we decide about pricing? Cite the pages.

> The Q1 plan changed in Drive. Update elevance-kb and tell me what changed.

> Check elevance-kb's sources against the Drive folder: what is new, changed or missing?

> Archive the 2025 pricing sheet in elevance-kb: it was replaced by the 2026 one.

The same repo works with [self-managed Pustaka](../README.md#quick-start). Clone it and open it in Claude Code or Codex at any time.

## Tools

| Tool | What it does |
| --- | --- |
| `pustaka_list` | your knowledge bases (repos with the GitHub topic `pustaka`) |
| `pustaka_create` | create a private knowledge base repo, optionally linked to a Drive folder |
| `wiki_index`, `wiki_search`, `wiki_read` | read a knowledge base (`kb: "owner/repo"`) |
| `wiki_ingest`, `wiki_update` | save source cards and pages. Each write is one commit, made as you |
| `wiki_sources`, `wiki_archive` | list all sources, retire one to the archive with a reason |

## Who can see what

- **Your GitHub permissions decide.** People who can read the repo can read the knowledge base. People who can push can change it. Share the repo on GitHub to share the knowledge base.
- **The service stores** your GitHub sign-in token and a working copy of the repos you use, on the server. Access tokens it gives to Claude or ChatGPT are stored only as hashes.
- **Beta:** sign-in is limited to an allow-list of GitHub accounts.

## Host your own

Pustaka Cloud is part of the open-source package. To run it on your own server:

1. **Create a GitHub OAuth App** at https://github.com/settings/applications/new. Use callback URL `https://<your-domain>/github/callback`.
2. **Install:** `python3 -m venv /opt/pustaka && /opt/pustaka/bin/pip install pustaka`.
3. **Create an environment file** (`chmod 600`):

   ```sh
   PUSTAKA_URL=https://<your-domain>
   GITHUB_CLIENT_ID=…
   GITHUB_CLIENT_SECRET=…
   PUSTAKA_ALLOWED_USERS=alice,bob     # empty = any GitHub user
   PORT=8791
   ```

4. **Run** `python -m pustaka.cloud` under systemd with `EnvironmentFile=` pointing at that file.
5. **Put HTTPS in front.** For example, nginx `proxy_pass http://127.0.0.1:8791` with `proxy_buffering off`, and a certificate from certbot.
6. **Check it:** `curl https://<your-domain>/.well-known/oauth-protected-resource/mcp` returns JSON, and `POST /mcp` without a token returns `401`.

State lives in `~/.local/share/pustaka-cloud`, or wherever `PUSTAKA_DATA` points. Back it up, or accept that users sign in again if it is lost. Knowledge itself always lives in GitHub.
