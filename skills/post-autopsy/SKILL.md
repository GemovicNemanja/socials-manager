---
name: post-autopsy
description: >-
  Explain why one of your X posts did better or worse than expected, with Social
  Manager. Compares it with its frozen range, how its impressions grew, its
  labels and similar posts, says how strong the evidence is for each
  explanation, checks whether an experiment covers the question, and proposes
  one when it doesn't.
---
# post-autopsy

Answer "why did this post do so well, or so badly?" as honestly as the data allows. Most single posts can't be explained with confidence, and saying so is a good answer; the useful outcome is often an experiment that will answer the question properly.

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

## 1. Find the post

From a record id (`post:12`), a link, a quote of its text or "my last post". Use `get_posts` (filter `status: above` or `below` when the member asks about surprises) to find it, and confirm with the member when more than one post could match.

## 2. The post itself

`get_post` returns its labels, its frozen forecast (median, 80% range, model and curve version, whether it was planned or as-of), every capture of its impressions by age, and its score.

- Where it landed: how far above or below the range, as a multiple of the median.
- How it grew: compare its early captures with its later ones. A post that was ordinary for its first hours and took off later suggests a second wave (a larger account's repost or reply, or later distribution); one that was strong from the first hour suggests its early engagers carried it. Treat both as hypotheses to check, not findings.
- Whether it was planned or an experiment slot, and with which arm.
- Whether the forecast was generic (priors only) at the time; generic ranges miss more often.

## 3. Compare

- Similar posts: from `get_posts`, the member's posts of the same type, format and topic. Show how many there are and how they landed. With fewer than about 5, say there are too few to compare.
- Context: `get_monitors` for alarms or ranking changes around the post's time, and `get_account_overview` for the follower count then.
- Labels: if a label looks wrong (format, topic, content kind, hook type), say so; correcting it (`set_label`) needs the member's yes and changes future comparisons, not the frozen forecast.

## 4. Explanations, with their evidence

List at most three candidate explanations, strongest first, each with one of these evidence labels:

- **Randomized evidence**: a running or concluded experiment's readout covers this lever.
- **Pattern**: seen across N of the member's posts, not randomized.
- **This post only**: a plausible story with nothing to check it against.

## 5. Turn the question into an experiment

Every planning or review step looks at the member's experiments, because they are the only way this account learns what actually works.

1. **What is running.** `get_experiments` with `include_suggestions: true` lists every experiment (scheduled, active, paused, pending approval, concluded) and the suggested ones (E01 to E09) with a power preview for this account. For each active or recently concluded experiment, `get_readout` gives the latest result and `get_experiment` its protocol, arms and slots.
2. **What it means for the question at hand.** Say which experiments the post, week or question falls under (their arms and the post types and labels they apply to), and what each readout says so far, in its own terms. "Keep going" and "near threshold" are answers too: they mean the evidence isn't there yet.
3. **Slots due.** `get_schedule` shows registered slots. A post in a registered slot follows the arm the slot was given, so tell the member which arm applies before anything else. When a running experiment has no slots registered for the coming days, offer to register them (`register_slots`, whole local days, up to 7 days ahead; ask first).
4. **Pending decisions.** `list_approvals` shows proposals and amendments waiting for the member. Name them; only the member can decide them.
5. **Propose when a real question is open.** When the member keeps asking about a lever no experiment covers (a hook style, images, link placement, timing, format, cadence), find the matching suggestion (E01 to E09) or describe a custom spec, run `power_check` first, and report its three numbers (power at 1.25x, 1.5x and 2x, and the effect it can detect with 80% power) in plain words. Propose only with the member's yes (`propose_experiment`). Per-post experiments with up to 3 factors and up to 4 weeks start at once; anything else waits for the member's approval. Don't propose one that would overlap a running experiment on the same lever, and don't propose more than the member's posting rate can power.

When the strongest explanation is a lever the member controls and no experiment covers it, this is the moment to propose one.

## Reply

One line on where the post landed against its range, the explanations with their evidence labels, and the experiment that covers the question or the one you propose (with its power in plain words). End with what the member could do differently, only where the evidence supports it.
