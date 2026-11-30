---
name: plan-post
description: >-
  Plan an X post with Social Manager before it goes out. Checks the draft's
  expected range against your recent posts and running experiments, tells you
  which experiment arm applies, suggests a stronger variant, proposes or updates
  an experiment when one would answer a real question, and freezes the forecast.
  Asks before every write.
---
# plan-post

Help the member get one post (or a few) ready and freeze its forecast before it goes out, so that the post is scored honestly and feeds the experiments. Read first, recommend, and write only after the member says yes.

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

## 1. What the member wants to post

Take the draft text, the type (original, quote, reply, self-reply), the format (text, image, video, link, thread) and the planned time from the member. When they give no time, ask; the planned time must be in the future and carry their time zone.

## 2. Where the account stands

- `get_briefing` (or `get_account_overview`): recent posts against their ranges, followers, and whether forecasts are still generic (`confidence`).
- `model_status`: priors only, or the member's own model.
- `get_posts` with `limit: 20`: how the recent posts of the same type and format did against their ranges. Use these only as context, never as proof.

## 3. Experiments

Every planning or review step looks at the member's experiments, because they are the only way this account learns what actually works.

1. **What is running.** `get_experiments` with `include_suggestions: true` lists every experiment (scheduled, active, paused, pending approval, concluded) and the suggested ones (E01 to E09) with a power preview for this account. For each active or recently concluded experiment, `get_readout` gives the latest result and `get_experiment` its protocol, arms and slots.
2. **What it means for the question at hand.** Say which experiments the post, week or question falls under (their arms and the post types and labels they apply to), and what each readout says so far, in its own terms. "Keep going" and "near threshold" are answers too: they mean the evidence isn't there yet.
3. **Slots due.** `get_schedule` shows registered slots. A post in a registered slot follows the arm the slot was given, so tell the member which arm applies before anything else. When a running experiment has no slots registered for the coming days, offer to register them (`register_slots`, whole local days, up to 7 days ahead; ask first).
4. **Pending decisions.** `list_approvals` shows proposals and amendments waiting for the member. Name them; only the member can decide them.
5. **Propose when a real question is open.** When the member keeps asking about a lever no experiment covers (a hook style, images, link placement, timing, format, cadence), find the matching suggestion (E01 to E09) or describe a custom spec, run `power_check` first, and report its three numbers (power at 1.25x, 1.5x and 2x, and the effect it can detect with 80% power) in plain words. Propose only with the member's yes (`propose_experiment`). Per-post experiments with up to 3 factors and up to 4 weeks start at once; anything else waits for the member's approval. Don't propose one that would overlap a running experiment on the same lever, and don't propose more than the member's posting rate can power.

For this post: when a registered slot is within about 30 minutes of the planned time, the post fills that slot. Tell the member what its arm requires (for example "outcome-first hook" or "link in the first reply") and do not register a separate planned post; the slot's forecast is already frozen. When the post falls under a running experiment but has no slot, suggest registering the day's slots instead of a one-off planned post.

## 4. The draft's expected range

Call `get_forecast` with `planned_at`, `text`, `post_type`, `post_format` and `topic`. It freezes nothing. Report the median and the 80% range, and any guardrail warnings (a near-duplicate of an earlier post is refused at registration; posts within 3 hours of each other get a warning).

For up to three variants worth comparing (another hook, format or time), call `get_forecast` for each and show them side by side. Say plainly what the differences rest on: the model's inputs (format, type, time, followers) and, while forecasts are generic, mostly starting assumptions. Your writing suggestions are your own advice; the model doesn't judge wording.

## 5. Recommend

One recommendation: which variant, at what time, and why, with each range. If an experiment applies, the experiment's arm decides, not your preference.

## 6. Freeze it (ask first)

On the member's yes, `register_planned_post` with the chosen `planned_at`, `text`, `post_type`, `post_format` and `topic`. Pass `accept_warnings: true` only when the member accepted a spacing warning. Report the frozen range and the record ids, and remind them to post the same text or within 30 minutes of the planned time so the run matches it.

## Reply

Lead with the recommendation and its range, then the experiment that applies (or "none running for this"), the variants compared, and what you froze or are waiting to freeze. Keep it to a short table and a few lines.
