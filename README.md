# LLM Wiki

Give different agents the same Markdown memory. A small index points to synthesized pages, each with links to source summaries. The agent can open the original when a question requires exact wording or fresh evidence.

The skill, wiki directory and originals live independently. You can keep a wiki in a private repository or in a project subdirectory. Anyone with access to the wiki can read its summaries. Match its audience to the underlying sources.

## Install

Copy the self-contained directory into your preferred client from this checkout. These commands skip existing installations. To update, review local changes before replacing the installed copy.

```sh
# Codex
mkdir -p "$HOME/.agents/skills"
test -e "$HOME/.agents/skills/llm-wiki" || cp -R skills/llm-wiki "$HOME/.agents/skills/"

# Claude Code
mkdir -p "$HOME/.claude/skills"
test -e "$HOME/.claude/skills/llm-wiki" || cp -R skills/llm-wiki "$HOME/.claude/skills/"
```

For project-only discovery use the corresponding directory under the project root. See the [Codex](https://developers.openai.com/codex/skills/) and [Claude Code](https://code.claude.com/docs/en/skills) guides. Both clients use the same [skill](skills/llm-wiki/SKILL.md).

## Try a local wiki

Start a fresh session in a disposable copy of [examples](examples). Keep harbor and originals side by side. Invoke with `$llm-wiki` in Codex or `/llm-wiki` in Claude Code.

1. Ask “Using harbor, what should a group of seven know about visiting Saturday?” The [visiting guide](examples/harbor/topics/visit.md) has both answers.
2. Ask “Quote the group policy exactly.” The agent should read only the relevant original for verification.
3. Edit originals/hours.md and ask “Refresh harbor from the revised hours notice.” Inspect the source card, visiting guide and activity log.
4. Add a new notice under originals and ask the agent to ingest it. Repeat to check that it reuses the same card.

## Start your own

Ask the agent to initialize a new directory, then register an allowed folder using [the configuration guide](skills/llm-wiki/references/format.md). Keep secrets in the client. A provider alias identifies an existing connection. It cannot grant permissions or install an MCP server.

The optional offline helper needs Python 3.10+ and PyYAML 6. Run from this checkout with an active virtual environment.

```sh
python3 -m pip install -r skills/llm-wiki/scripts/requirements.txt
python3 skills/llm-wiki/scripts/wiki.py init ../my-wiki --name "My wiki"
python3 skills/llm-wiki/scripts/wiki.py check examples/harbor
python3 skills/llm-wiki/scripts/wiki.py affected examples/harbor src-hours
python3 -m unittest discover -s tests -v
```

The helper checks dedicated wiki directories, including all Markdown files below them. It checks metadata, ids, reachability and simple inline relative .md links without spaces. It does not evaluate factual accuracy, check live revisions or parse every Markdown dialect.

## Scope

Phase 1 provides agent instructions, templates, a [provider contract](skills/llm-wiki/references/providers.md), a fictional filesystem example and offline tools. The agent performs retrieval, synthesis and updates on request. Dedicated Google Drive integration and scheduled synchronization are future work.

Inspired by Andrej Karpathy’s [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).
