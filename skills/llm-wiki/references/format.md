# Wiki format v1

Create a fresh directory using the helper below (Python 3.10+ and PyYAML 6). Substitute the actual skill and destination paths.

    python3 <skill>/scripts/wiki.py init <new-directory> --name "Team handbook"

For manual setup, copy assets/starter into a new directory and set name in wiki.yaml. Preserve existing work. No Git repository is required.

## Configuration

wiki.yaml contains integer version 1, a nonempty name and a providers mapping. Each provider key is a unique local alias with a kind and a root string. Example fragment for two separate connections:

    providers:
      research:
        kind: google-drive
        root: "folder-id"
      notes:
        kind: filesystem
        root: "../notes"

Resolve filesystem roots relative to wiki.yaml. Validate the resolved location against the user's allowed scope, including symlinks. Configuration identifies data, it does not grant access.

## Pages

Use UTF-8. Treat index.md and log.md as plain Markdown. Each other Markdown file is a page with YAML frontmatter between two lines of three dashes. Use unique lowercase kebab-case ids. Keep ids stable across renames. Use relative Markdown links and descriptive filenames without spaces.

- [Source template](../assets/source.md) goes in sources/. One page per (provider alias, source_id). Quote opaque identifiers, dates and revision strings. Use null for unknown revision. locator is a browser URL or provider-relative path. checked is the date the original was read. A source may be current, stale or unavailable.
- [Knowledge template](../assets/page.md) goes in any suitable folder. type is topic, entity or decision. sources lists one or more source page ids. updated is the last substantive edit date. Use status current, stale or disputed. For a decision record, capture who decided, when, alternatives and rationale if documented. For an entity, include distinguishing names and relationships.

Use ISO calendar dates. Link each page from a reachable index. Group related entries in nested index.md files as the root grows. Give every entry a one-line description so readers can select a branch. Keep log.md chronological and append only meaningful changes. Never put actual wiki data in the installed skill.
