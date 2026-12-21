# Example 1: local notes

The originals are four short Markdown files in [`raw/`](raw). The agent read them and wrote the wiki in [`wiki/`](wiki).

| Original in `raw/` | Became |
| --- | --- |
| `opening-hours.md` | [source card](wiki/sources/src-opening-hours.md) |
| `group-visits.md` | [source card](wiki/sources/src-group-visits.md) |
| `accessibility.md` | [source card](wiki/sources/src-accessibility.md) |
| `2026-11-12-staff-meeting.md` | [source card](wiki/sources/src-staff-meeting-2026-11-12.md) and a [decision record](wiki/decisions/saturday-opening-time.md) |
| all four | one [topic page](wiki/topics/planning-a-visit.md) that answers "how do I plan a visit?" |

## Questions to ask your agent

> Using the Harbor wiki, what should a group of seven know about visiting on a Saturday in February 2027?

Expected: opens 11:00 from 9 January 2027, reserve two days ahead, east entrance is step-free, closing time not decided. The agent should answer from `topics/planning-a-visit.md` without opening `raw/`.

> Why did Saturday opening change?

Expected: answered from the decision record (one volunteer before 11:00; rejected alternative).

## Try retiring a source

1. Ask: *"The staff meeting notes are outdated. Archive them."*
2. The notes card and the decision that relied only on it move to `wiki/archive/`, with a reason. `planning-a-visit` is marked `stale`, and the agent rewrites it without them.
3. Ask: *"What did the staff decide about Saturdays before?"* The agent finds the answer in the archive and says so.

Or run it yourself: `pustaka archive -C /tmp/harbor src-staff-meeting-2026-11-12 --reason "Outdated"`.

## Try an update

1. In your copy, edit `raw/group-visits.md`: change "six or more" to "eight or more".
2. Ask: *"raw/group-visits.md changed. Update the wiki."*
3. The agent refreshes `src-group-visits`. The topic page is marked `stale` until the agent rewrites it, then it's `current` again. `log.md` records both steps.
