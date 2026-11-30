---
name: social-manager-help
description: >-
  Fix or explain Social Manager on this Mac. Diagnoses missing MCP tools, X
  sign-in and reconnect errors, daily runs that didn't happen, the dashboard,
  updates, costs, backups and uninstalling, with read-only checks first, and
  asks before running anything that changes the install.
---
# social-manager-help

Diagnose and fix Social Manager problems on the member's Mac, or explain how a part of it works. Check first with read-only commands and tools, explain what you found in plain words, and ask before anything that changes the install. Never print `.env`, tokens or Client IDs.

The install lives in `~/socials-manager` (a test install in `~/socials-manager-<name>`). Commands below run from that folder as `.venv/bin/socialmgr <command>`.

## Ground rules

Social Manager runs on the member's own Mac (https://github.com/GemovicNemanja/socials-manager) and gives agents the member's X data through the `socialmgr` MCP server. Every post gets an expected range (an 80% range of its impressions 48 hours after posting), frozen before the post exists, and is scored against it once it is 48 hours old. These rules apply to every step of this command.

- **Needs the tools.** If no `socialmgr` tools are available, stop. Say that Social Manager isn't installed, or isn't connected to the app you're running in, and never answer from memory or from another person's data. The install command is in that repository's README; it connects Claude Code by itself. Cursor and Codex need the server added to their own MCP settings (the README's "Other agent apps" section has the entry). Then restart the app you're running in: a session started before that never sees the tools.
- **Every number comes from a tool.** Show only numbers a `socialmgr` tool returned in this session, and quote the record ids (`post:12`, `slot:4`, `forecast:40`, `E03`) so the member can check them. Never estimate impressions, followers or effects yourself.
- **Say how much the model knows.** While a result says `confidence: too early`, or `model_status` says the champion is still priors only, say that the ranges come from generic starting assumptions and are wide. The member's own model takes over only after it passes its release checks.
- **Outcomes mean where a post landed in its range.** "Above" means at or past the 80th percentile of its forecast (the top fifth of its range or beyond), "below" at or under the 20th, anything else "as expected". A post can be "above" and still inside its 80% range; calibration counts the 80% range itself.
- **Read the whole period.** `get_posts` returns posts newest first, at most 200 per call, with the total count. For any report over a period, page with `offset` until the oldest post returned is older than the period's start or every post has been read, and say how many posts the period holds. If you couldn't read them all, say the report is incomplete and what it covers.
- **A forecast counts only when frozen before the post.** Planned posts (`register_planned_post`) and experiment slots freeze it in advance. Never register a post that already went out; past posts get their forecast automatically at the next run.
- **Causes come only from experiments.** Only a randomized experiment's readout supports "this change gets more impressions". Anything else is a pattern: say so, and say how many posts it rests on.
- **Experiment results in the readout's own terms.** An effect is a ratio with its 80% interval, P(lift > 1.1x) and the readout's decision. Say "confirmed" only when the readout says e-LOND confirmed it. Never stop, amend or restart an experiment because an interim result looks good or bad. `stop_experiment` is for real problems, and a stopped experiment never counts as confirmed.
- **Limits.** You can't post, like, reply or follow on X, change a frozen forecast, or approve anything. Approvals belong to the member (`.venv/bin/socialmgr approvals` and `.venv/bin/socialmgr approve <id>` in the install folder, `~/socials-manager`, or the Experiments screen).
- **Ask before every write.** Get the member's yes before `register_planned_post`, `register_slots`, `propose_experiment`, `schedule_experiment`, `amend_experiment`, `stop_experiment`, `set_goal`, `set_label` or `start_run`. `start_run` reads from X and costs about 0.05 to 0.20 USD of the member's X credit.
- **Plain words.** Lead with the answer. Name things the way the dashboard does (Overview, Posts, Experiments, Account, Forecasts), not by tool or table names.

This command is the exception to "Needs the tools": when the `socialmgr` tools are missing, that is the first thing to diagnose.

## Symptoms and fixes

| Symptom | Check | Fix |
|---|---|---|
| No `socialmgr` tools | Which app you're running in. Claude Code: `claude mcp get socialmgr` shows the command and whether it connects. Cursor: the `socialmgr` entry in `~/.cursor/mcp.json` (or Settings, MCP). Codex: `codex mcp list`, or `[mcp_servers.socialmgr]` in `~/.codex/config.toml`. | Claude Code: paste the install command again (it re-registers the server). Cursor or Codex: add the entry from the README's "Other agent apps" section. Then restart that app: a session started before the change never sees the tools. |
| "X refused to refresh the token", or a run says to reconnect | `get_run_status`, or the last lines of `data/logs/daily-run.log` | Run `.venv/bin/socialmgr connect` in the member's own Terminal and approve in the browser while signed in to X as their account. X keeps one sign-in per account per X app, so connecting a second install signs the first one out. |
| X shows "You weren't able to give access to the App" | The Client ID in setup must be the OAuth 2.0 Client ID (about 34 characters) from the app's Keys and tokens tab, and the app's callback URI must be `http://127.0.0.1:8765/auth/x/callback` | Paste the install command again with ` -- --reconfigure` at the end and enter the right Client ID. |
| No data today, or the daily run didn't happen | `.venv/bin/socialmgr schedule` (its time), `get_run_status`, `data/logs/daily-run.log` | A run missed while the Mac was asleep, off or logged out happens at wake or login. To run now, `start_run` (ask first; it costs about 0.05 to 0.20 USD of X credit). A failed run shows a macOS notification with the reason. |
| The dashboard doesn't open | `.venv/bin/socialmgr launch` prints the address or the error; `data/logs/serve.log` | Open the Social Manager app again. If another program holds port 8765, quit it. |
| Something new isn't there yet, or "updates are paused" | `git -C ~/socials-manager status` | Installs update themselves before each daily run, or now with `.venv/bin/socialmgr update`. Updates pause when files in the install were edited: undo the edits (ask first) or keep the install as it is. |
| Spending | `get_account_overview` shows this month's X spend against the cap | The cap is `SOCIALMGR_MONTHLY_CAP_USD` in `.env` (default 15 USD); collection stops when it is reached. The X developer portal has its own spending limit. |
| Where the data is, or restoring it | `data/socialmgr.sqlite3` and the backup folder chosen at setup | Every run backs up: daily for 14 days, weekly for 12 weeks, monthly for good. `.venv/bin/socialmgr restore <file>` backs up the current database first (ask before running it). |
| `ModuleNotFoundError` or files that vanish | Whether the install folder is inside iCloud's Desktop or Documents | Keep the install in `~/socials-manager`; pasting the install command again protects an install that sits in iCloud. |
| Remove Social Manager | | `.venv/bin/socialmgr uninstall` removes the app, the daily run and the MCP server; the data folder stays until the member deletes it. Ask first. |

## How it works, when asked

- Every post gets an 80% range for its impressions at 48 hours, frozen before the post (planned posts and experiment slots) or at the first run that sees it. Two days later it is scored above, as expected or below.
- Forecasts start from generic assumptions. After about 40 of the member's posts have matured, their own model is tested against a simple baseline and takes over only if it passes every release check.
- Experiments are randomized per post, decided by a coin flip balanced within each day, and read out with intervals; "confirmed" needs an e-LOND rejection.
- Each member's data stays on their Mac. No one else, including the team, sees it unless the member shares an export.

## Reply

What you checked, what you found, and the fix (done, or waiting for the member's yes). One short paragraph or a few bullets.
