# Claude Code adapter notes

Optional implementation notes for running this skill in Claude Code. Nothing here changes
the workflow defined in `SKILL.md` — it only maps generic capabilities the skill asks for
to Claude Code's specific tool names, for discoverability. Other agents should read
`SKILL.md` alone and map the same generic capabilities to their own equivalent tools.

| Generic capability requested in SKILL.md | Claude Code tool |
|---|---|
| Ask the user a multiple-choice clarifying question | `AskUserQuestion` |
| Browser automation to open pages and take screenshots | `mcp__Claude_Browser__*` tools (`navigate`, `computer`, `read_page`) |
| Run JavaScript in the page to read element coordinates | `mcp__Claude_Browser__javascript_tool` |
| Read an image file back for the mandatory self-review pass | `Read` (supports image files directly) |
| Confluence/Jira read access (Phase 1, `scan_handbook.py` companion reads) | The `fetch-atlassian-data` skill from this toolkit, or an installed Confluence/Jira connector |

## Session-scheduling caveat

Claude Code offers two built-in scheduling mechanisms that are **not** suitable for the
monthly scan described in `references/scan-setup.md`:

- An in-session cron-like scheduler only lives for the current session and expires after a
  few days.
- Cloud-hosted scheduled agents/routines cannot reach a Confluence/Jira instance that sits
  behind a corporate network or VPN, and should not hold long-lived write credentials to it.

Use the operating-system-level scheduler instead (launchd, cron, systemd timer, Task
Scheduler) as documented in `references/scan-setup.md`.
