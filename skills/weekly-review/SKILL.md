---
name: weekly-review
description: >-
  Review your last week on X with Social Manager. Posts against their frozen
  ranges, how well forecasts were calibrated, followers against their forecast,
  open drift alarms, every running experiment's readout and slots, then next
  week's plan with experiments to start or update. Asks before registering or
  proposing anything.
---
# weekly-review

Give the member one clear picture of their past week and a short plan for the next one, with the experiments kept up to date. Read first; write only what the member agrees to.

Without other instructions the week is the last 7 days up to now, in the member's time zone. "Last calendar week" or a date range from the member replaces it.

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

Run these reads together:

- `get_briefing` and `get_account_overview`: the latest run, followers and their trend, 7-day impressions against the expected range, spend.
- `get_posts` with `limit: 200`, paging with `offset` until it reaches posts older than the week (see "Read the whole period"), then keep the week's posts: each with its 48-hour impressions and status (above, as expected, below, provisional).
- `get_calibration`: how many of the last matured originals landed inside their 50% and 80% ranges, against the expected share.
- `get_follower_forecast`: followers against the frozen follower forecast, and goal status if a goal is set.
- `get_monitors`: open drift alarms and recent changes that can shift performance (for example a ranking change at X).
- `model_status`: priors only or the member's own model, and any promotion review this week.
- `get_run_status`: whether every daily run in the week finished; a missing run means the week's data may be incomplete.

## 2. Experiments

Every planning or review step looks at the member's experiments, because they are the only way this account learns what actually works.

1. **What is running.** `get_experiments` with `include_suggestions: true` lists every experiment (scheduled, active, paused, pending approval, concluded) and the suggested ones (E01 to E09) with a power preview for this account. For each active or recently concluded experiment, `get_readout` gives the latest result and `get_experiment` its protocol, arms and slots.
2. **What it means for the question at hand.** Say which experiments the post, week or question falls under (their arms and the post types and labels they apply to), and what each readout says so far, in its own terms. "Keep going" and "near threshold" are answers too: they mean the evidence isn't there yet.
3. **Slots due.** `get_schedule` shows registered slots. A post in a registered slot follows the arm the slot was given, so tell the member which arm applies before anything else. When a running experiment has no slots registered for the coming days, offer to register them (`register_slots`, whole local days, up to 7 days ahead; ask first).
4. **Pending decisions.** `list_approvals` shows proposals and amendments waiting for the member. Name them; only the member can decide them.
5. **Propose when a real question is open.** When the member keeps asking about a lever no experiment covers (a hook style, images, link placement, timing, format, cadence), find the matching suggestion (E01 to E09) or describe a custom spec, run `power_check` first, and report its three numbers (power at 1.25x, 1.5x and 2x, and the effect it can detect with 80% power) in plain words. Propose only with the member's yes (`propose_experiment`). Per-post experiments with up to 3 factors and up to 4 weeks start at once; anything else waits for the member's approval. Don't propose one that would overlap a running experiment on the same lever, and don't propose more than the member's posting rate can power.

For the week: what each running experiment added (posts per arm), the current readout, and whether next week's slots are registered.

## 3. What the week says

- Posts: how many, how many above, as expected and below their ranges. When forecasts are well calibrated, about 1 in 10 posts lands above its 80% range and 1 in 10 below by chance; more than that over several weeks is a signal, one week is not.
- The two or three biggest surprises, each with its record id, its impressions and its range, and the honest reason if there is one ("no clear reason" is allowed). Offer `/post-autopsy` for any the member wants to understand.
- Followers against their forecast range.
- Anything that needs attention: open alarms, failed runs, pending approvals, a goal that turned "not working".

## 4. Next week

Two or three concrete actions, each tied to evidence: keep posting at the experiment's slots, register next week's slots, start a proposed experiment, change a goal, fix a missing label. Then ask which ones to do now, and do only those (`register_slots`, `propose_experiment` after `power_check`, `register_planned_post`, `set_goal`, `set_label`).

## Reply

A short headline (the one thing this week showed), a small table of the week's numbers with their ranges, the experiments section, the surprises, and the numbered actions. No more than a screen.
