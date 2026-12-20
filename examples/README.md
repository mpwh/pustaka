# Examples

Three small knowledge bases about the same fictional place, the **Harbor Reading Room**. They differ only in **where the original documents live**:

| Example | Originals live in | Look at this to see… |
| --- | --- | --- |
| [01-local-notes](01-local-notes) | Markdown files in `raw/` | a complete wiki: source cards, a topic page, a decision record |
| [02-google-drive](02-google-drive) | a Google Doc in Drive | how a wiki points to documents it does not store |
| [03-mixed-sources](03-mixed-sources) | `raw/` **and** Google Drive | one page that combines both kinds of source |

All data is made up. The Drive ids are placeholders (`EXAMPLE_FOLDER_ID`, `EXAMPLE_DOCUMENT_ID`).

## How to read an example

Every example has the same shape:

```text
01-local-notes/
├── wiki.yaml          # name of the wiki + where the originals live
├── raw/               # original documents (only when they are local files)
└── wiki/              # everything the agent writes
    ├── index.md       # start here: one line per page
    ├── log.md         # what changed, when
    ├── sources/       # one "source card" per original: summary + link back
    ├── topics/        # synthesized answers that combine several sources
    └── decisions/     # who decided what, when, and why
```

Open `wiki/index.md` first, the same way an agent does.

## Try one without changing it

Copy the example to a temporary folder before you run commands, so the checked-in files stay untouched:

```sh
cp -R examples/01-local-notes /tmp/harbor
python skills/llm-wiki/scripts/wiki.py search /tmp/harbor "group saturday"
python skills/llm-wiki/scripts/wiki.py affected /tmp/harbor src-opening-hours
python skills/llm-wiki/scripts/wiki.py check /tmp/harbor
```

Or open the copy in Codex or Claude Code with the skill installed and ask the questions in each example's README.

These examples were generated with the CLI ([`ingest` and `update`](../docs/cli.md)), so they are exactly what the tools produce.
