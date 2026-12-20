# LLM Wiki

Build a Markdown knowledge base with Codex or Claude Code. Share it through an optional read-write MCP server. The agent reads originals and writes summaries. The same Python core validates and stores edits from either interface.

## Try it locally

Use Python 3.10+ and a fresh checkout. These commands create an isolated wiki without modifying the example.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r mcp/requirements.txt
DEMO=$(mktemp -d)
cp -R examples/hybrid "$DEMO/harbor"
WIKI=skills/llm-wiki/scripts/wiki.py
python "$WIKI" index "$DEMO/harbor"
python "$WIKI" search "$DEMO/harbor" Saturday
python "$WIKI" read "$DEMO/harbor" visit
```

Try a write and check the resulting Markdown.

```sh
echo 'The north lot has bicycle parking.' > "$DEMO/harbor/raw/bikes.md"
echo '{"id":"src-bikes","title":"Bicycle parking","provider":"local","source_id":"bikes.md","locator":"bikes.md","body":"Bikes can park in the north lot."}' | python "$WIKI" ingest "$DEMO/harbor"
echo '{"id":"cycling","title":"Cycling to Harbor","body":"Use the north lot for bike parking.","sources":["src-bikes"]}' | python "$WIKI" update "$DEMO/harbor"
python "$WIKI" affected "$DEMO/harbor" src-bikes
python "$WIKI" check "$DEMO/harbor"
```

## Install the skill

For a skill-only setup, install just `skills/llm-wiki/scripts/requirements.txt` in the Python environment your agent uses. Copy the skill into one or both client directories. The commands skip existing installations.

```sh
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
test -e "$HOME/.agents/skills/llm-wiki" || cp -R skills/llm-wiki "$HOME/.agents/skills/"
test -e "$HOME/.claude/skills/llm-wiki" || cp -R skills/llm-wiki "$HOME/.claude/skills/"
```

For project-only discovery use the corresponding directories in your project. Start a fresh session with the Python environment active. Invoke [Codex](https://developers.openai.com/codex/skills/) with `$llm-wiki` or [Claude Code](https://code.claude.com/docs/en/skills) with `/llm-wiki`. Both use [the same skill](skills/llm-wiki/SKILL.md).

## Start a real wiki

```sh
python skills/llm-wiki/scripts/wiki.py init ../team-wiki --name "Team handbook"
```

Put Markdown originals in raw/. Add external provider aliases to wiki.yaml as needed. Each wiki has its own directory, index and log. Keep separate audiences in separate roots. Only give wiki readers access to summaries they are authorized to see.

| Example | What to try |
| --- | --- |
| [Local](examples/local) | Edit the access notice, then ask the agent to refresh affected pages. |
| [External](examples/external) | Inspect a Drive source card and its linked topic. |
| [Hybrid](examples/hybrid) | Ask where a group of seven can find step-free access on Saturday. |
| [Legacy](examples/harbor) | Check the original flat format without migration. |

Hosted identifiers in these examples are fictional. For live ingestion configure an authorized connector and use the actual folder id. The server never downloads documents. It accepts summaries from the connecting agent. A connector supplies original content only when the agent needs it.

- [Wiki format and providers](skills/llm-wiki/references/format.md)
- [Ingestion and JSON examples](skills/llm-wiki/references/ingest.md)
- [Updates and conflict handling](skills/llm-wiki/references/update.md)
- [MCP deployment and Drive walkthrough](docs/mcp.md)

Run `python -m unittest discover -s tests -v` after installing the MCP dependencies. Tests launch temporary local MCP servers. No cloud account is required.

Inspired by Andrej Karpathy’s [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
