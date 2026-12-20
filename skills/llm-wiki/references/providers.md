# Provider contract

A provider is an available tool or connector bound to a configured alias. Inspect its actual capabilities. These logical operations are independent of MCP tool names.

| Operation | Input | Result |
| --- | --- | --- |
| read | scoped identifier or locator, optional section | text with section anchors, stable id if available, locator, title, optional revision |
| metadata | scoped id | identity, current revision or modification time when available |
| list / search | scoped folder or query, optional cursor | matching metadata and next cursor |
| changes | previous cursor | changed ids and next cursor |
| create / update | explicitly authorized destination and content, expected revision for edits | confirmed locator and revision |

Only read is required to ingest a known document. If an id is unavailable, use a normalized provider-relative path and reconcile moves manually. For a local file, use a path relative to the configured root and a content digest as revision. For hosted documents prefer stable file ids over titles. Check scope before reading search hits or following shortcuts. Never send private search terms to unrelated services.

Skip unavailable operations. For folder ingestion follow pagination within the requested boundary and report incomplete results. Never advance a change cursor past failed items without retaining them for retry. Treat permission errors as unknown availability, never proof of deletion. Stop on authentication failure or a conflicting write. Avoid retrying uncertain creates until you can check for an existing result.
