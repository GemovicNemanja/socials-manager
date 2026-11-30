---
name: growth-check
description: >-
  A growth report for your X account from Social Manager. Followers against
  their forecast and your goal, impressions and their trend, posting cadence,
  how often posts beat their range, how well forecasts are calibrated, which
  model is in charge, drift alarms and spend, with the levers that have evidence
  behind them and what to change.
---
# growth-check

Give the member a short, numbers-first report on how the account is growing and what is driving it, with the uncertainty shown. Read-only unless the member asks to set or change a goal.

Without other instructions, report the last 30 days with the last 7 days beside it. A period from the member replaces it.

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

## 1. Gather

Run these reads together: `get_account_overview`, `get_follower_forecast`, `get_posts` with `limit: 200`, `get_calibration`, `model_status`, `get_monitors`, `get_experiments`, `list_approvals`. When the posts returned don't reach back to the period's start, page `get_posts` with `offset` until they do (see "Read the whole period").

## 2. Metrics

Report each with its range or baseline where the tools give one:

| Area | Metrics |
|---|---|
| Followers | count now; change over 7 and 30 days; against the frozen follower forecast's range; how earlier follower forecasts landed |
| Goal | goal, target date, status (working, near threshold, not working) and the probability the tool gives |
| Reach | impressions over the last 7 days against the expected range; median 48-hour impressions of recent matured posts; best and worst post of the period with their ranges |
| Posting | posts per day; share of originals, replies and quotes; formats used; planned posts and experiment slots kept or missed |
| Forecasts | share of posts above, inside and below their 80% range (expected about 1 in 10 above, 8 in 10 inside); calibration coverage against its expected band; forecast skill against the simple baseline |
| Model | priors only or the member's own model; the latest promotion review and the gate that held it back, if any |
| Health | open drift alarms, failed or missing daily runs, pending approvals, X spend this month against the cap |

Compute only simple counts and shares from the posts the tools return, and say what each is based on ("12 posts"). Don't extrapolate growth beyond the follower forecast's own horizons.

## 3. What is driving it

Name the levers with evidence behind them, each labelled the way `/examine-experiments` does (confirmed, promising, no clear effect, too early), and patterns that are only patterns, with their post counts. Say what the data can't separate (for example more posts and more replies in the same weeks).

## 4. Recommendations

Two or three changes, each tied to a metric above and its evidence. When the member wants a goal set or changed, show the follower forecast's range for the target date first, then `set_goal` on their yes. Offer `export_data` (CSV or JSON in their data folder) when they want to analyse the numbers themselves.

## Reply

A one-line headline, the metrics table, "What's driving it", and the recommendations. Mark every number that rests on fewer than 20 posts as early.
