---
name: examine-experiments
description: >-
  Find out what actually works on your X account, from your Social Manager
  experiments. Every experiment's result in plain words, what is confirmed,
  promising, unclear or too early, what each means for what you post, which
  questions are still open, and which experiment to run next. Asks before
  proposing or changing anything.
---
# examine-experiments

Turn the member's experiments into a plain answer to "what works for me, and what doesn't?". The answer is only as strong as the readouts: say which findings are confirmed, which are promising, and which are still noise.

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

## 1. Every experiment and its result

Every planning or review step looks at the member's experiments, because they are the only way this account learns what actually works.

1. **What is running.** `get_experiments` with `include_suggestions: true` lists every experiment (scheduled, active, paused, pending approval, concluded) and the suggested ones (E01 to E09) with a power preview for this account. For each active or recently concluded experiment, `get_readout` gives the latest result and `get_experiment` its protocol, arms and slots.
2. **What it means for the question at hand.** Say which experiments the post, week or question falls under (their arms and the post types and labels they apply to), and what each readout says so far, in its own terms. "Keep going" and "near threshold" are answers too: they mean the evidence isn't there yet.
3. **Slots due.** `get_schedule` shows registered slots. A post in a registered slot follows the arm the slot was given, so tell the member which arm applies before anything else. When a running experiment has no slots registered for the coming days, offer to register them (`register_slots`, whole local days, up to 7 days ahead; ask first).
4. **Pending decisions.** `list_approvals` shows proposals and amendments waiting for the member. Name them; only the member can decide them.
5. **Propose when a real question is open.** When the member keeps asking about a lever no experiment covers (a hook style, images, link placement, timing, format, cadence), find the matching suggestion (E01 to E09) or describe a custom spec, run `power_check` first, and report its three numbers (power at 1.25x, 1.5x and 2x, and the effect it can detect with 80% power) in plain words. Propose only with the member's yes (`propose_experiment`). Per-post experiments with up to 3 factors and up to 4 weeks start at once; anything else waits for the member's approval. Don't propose one that would overlap a running experiment on the same lever, and don't propose more than the member's posting rate can power.

For each experiment that has a readout, take from `get_readout`: each factor's effect as a ratio with its 80% interval, P(lift > 1.1x), the decision (adopt, reject, near threshold, keep going), the randomization-test p, the health checks, and whether e-LOND confirmed it. From `get_experiment`: the question, the arms, posts per arm, protocol amendments and deviations (posts that broke their arm).

## 2. Sort the findings

Put every factor in exactly one group:

- **Confirmed**: the readout says e-LOND confirmed it. Only these count as established for this account.
- **Promising**: decision adopt or near threshold, not confirmed. Likely real, worth keeping, not yet proven.
- **No clear effect**: decision reject, or an interval that covers no change after the planned posts. "No effect found" is a result: it frees the member from a habit that wasn't helping.
- **Too early**: keep going, or too few posts per arm.
- **Not trustworthy**: failed health checks, many deviations, or stopped early. Say why, and don't use it as evidence.

Translate each into what it means for posting, in one sentence ("Opening with the result got about 1.4x the impressions (80% range 1.1x to 1.8x); confirmed. Keep doing it."). Use the readout's numbers, rounded to two significant figures.

## 3. What is still open

From the member's questions, the `/post-autopsy` patterns and the suggestions (E01 to E09), list the open questions worth an experiment, ranked by how much the answer would change what the member posts and by power at their posting rate (`power_check`). Say plainly when the member's posting rate is too low to answer a question in four weeks.

## 4. Next experiment (ask first)

Recommend at most one or two to start next, given what is already running. Propose only with the member's yes (`propose_experiment`), and register slots for the coming days (`register_slots`) when they want to start now. Pending approvals stay the member's to decide.

## Reply

A table: experiment, question, status, posts per arm, effect (ratio and 80% range), decision, confirmed. Then "What works", "Promising", "No clear effect" and "Too early" as short lists with one sentence each, then the open questions and the recommended next experiment.
