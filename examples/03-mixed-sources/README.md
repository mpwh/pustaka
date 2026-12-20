# Example 3: mixed sources

One wiki, two places for originals:

```yaml
# wiki.yaml
providers:
  local:            # Markdown files in raw/
    kind: filesystem
    root: ./raw
  drive:            # Google Docs in a Drive folder
    kind: google-drive
    root: "EXAMPLE_FOLDER_ID"
```

- [`raw/accessibility.md`](raw/accessibility.md) is a local file. Its source card: [src-accessibility](wiki/sources/src-accessibility.md).
- The project brief is a Google Doc. Its source card: [src-project-brief](wiki/sources/src-project-brief.md).
- The [topic page](wiki/topics/planning-a-visit.md) combines both and cites each one.

Each source card records which provider it came from, so an agent knows whether to open a local file or call its Drive connector when it needs the original.

## Question to ask your agent

> What should a group of seven know about visiting on Saturday? Cite where each fact comes from.

Expected: 11:00 opening and table reservation (Drive brief), step-free east entrance (local notice), closing time unknown.
