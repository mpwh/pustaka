# Wiki format v1

Create a fresh knowledge base with the `pustaka` command. It also installs this skill, AGENTS.md and CLAUDE.md, and runs git init. Add `--drive <folder URL>` to register a Google Drive folder.

    pustaka new <new-directory> --name "Team handbook"

Without the command, copy assets/starter into a new directory and set name in wiki.yaml. Preserve existing work. No Git repository is required.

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

New instances use layout: nested. All wiki page paths below are relative to wiki/ next to wiki.yaml. The default local provider points to raw/ alongside wiki/. Original files under raw/ are outside wiki validation. Existing instances without layout use the original flat format with pages beside wiki.yaml. Keep flat originals outside the wiki directory. Use one independent root per audience.

Use UTF-8. Treat index.md and log.md as plain Markdown. Each other Markdown file is a page with YAML frontmatter between two lines of three dashes. Use unique lowercase kebab-case ids. Keep ids stable across renames. Use relative Markdown links and descriptive filenames without spaces.

- [Source template](../assets/source.md) goes in sources/. One page per (provider alias, source_id). Quote opaque identifiers, dates and revision strings. Use null for unknown revision. locator is a browser URL or provider-relative path. checked is the date the original was read. A source may be current, stale, unavailable or archived.
- [Knowledge template](../assets/page.md) goes in any suitable folder. type is topic, entity or decision. sources lists one or more source page ids. updated is the last substantive edit date. Use status current, stale, disputed or archived. For a decision record, capture who decided, when, alternatives and rationale if documented. For an entity, include distinguishing names and relationships.

Use ISO calendar dates. Link each page from a reachable index. Group related entries in nested index.md files as the root grows. Give every entry a one-line description so readers can select a branch. Keep log.md chronological and append only meaningful changes. Never put actual wiki data in the installed skill.

In nested wikis Pustaka generates `sources/index.md` (all active source cards) and `archive/index.md` (retired pages) on every write. Never edit them by hand. Retired pages live under `archive/`, keeping their folder (for example `archive/sources/`), with `archived` and `archived_reason` fields. See [sources](sources.md).
