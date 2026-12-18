# Social Manager

A local analytics and experimentation workbench for one X account. Each team member runs their own copy on their own Mac, for their own account. Every post gets a forecast frozen before it is published (an 80% range of 48-hour impressions) and is scored against it once it is 48 hours old. See [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) for the plan and [`docs/MODEL.md`](docs/MODEL.md) for the statistics.

## Status

**M1, M2 and M3 are built** (the status sections in the plan, §9, have the details). What works today:

- `socialmgr connect` links your X account (OAuth 2.0 with PKCE; tokens stay in the local database).
- `socialmgr run` collects your posts, metrics and followers, labels new posts, freezes forecasts, scores posts that reached 48 hours, reviews the model, gives posts under 48 hours a provisional estimate, runs the drift monitors and experiments, freezes a follower forecast and updates goal status, then writes a briefing and makes a backup. An interrupted run picks up where it stopped.
- Five screens: Overview, Posts, Experiments, Account (followers against their forecast, goal, next posts) and Forecasts (model card, release gates, calibration, drift monitors); planned posts and experiment slots; the MCP server for Claude Code.

Know before you read the numbers:

- **Forecasts start prior-only.** They come from the model's priors until 40 of your posts have matured; then a promotion review backtests the owner-level model and switches to it only if every release gate passes (Forecasts shows each gate). Until then forecasts are labelled `prior_only_uncalibrated` and agent answers say confidence "too early".
- **Drift monitors switch on at 20 matured posts**, and the follower forecast is labelled prior-only for its first 4 weeks of counts.
- **Reposts are stored but never forecast, scored or shown.** They are someone else's content (X reports 0 impressions for them).

## Setting it up on your Mac

### One command (teammates start here)

Open Terminal and paste:

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/GemovicNemanja/socials-manager/main/scripts/bootstrap.sh)"
```

It walks you through everything, in about 10 minutes (most of it is creating your X developer app):

- installs what's missing, just for Social Manager: Apple's Command Line Tools (git), [uv](https://docs.astral.sh/uv/) and Python 3.13, Node 24 and pnpm, and [Claude Code](https://claude.com/claude-code);
- downloads the code to `~/socials-manager` (no GitHub account needed);
- asks for your X handle, time zone and whether you have Premium; shows how to create your X developer app (it opens the portal) and asks for its Client ID; asks where backups should go (Proton Drive, iCloud Drive or other synced folders it finds, or this Mac only);
- connects your X account in the browser, registers the `socialmgr` MCP server with Claude Code for every folder, adds the [agent skills](#agent-skills), and signs you in to Claude Code if needed;
- creates the **Social Manager** app in `~/Applications` (Spotlight: "Social Manager"): opening it starts the server if it isn't running and opens the dashboard;
- schedules the **daily run** at a time you choose (09:00 by default; missed while the Mac sleeps, is off or logged out, it runs when you're back) and starts the first collection;
- adds the **post watch**, which picks up new posts every 15 minutes while the Mac is awake (see below).

**Updating happens on its own.** Before each daily run, the install fast-forwards to the latest `main` (which only moves after CI passes), reinstalls, rebuilds the web app if it changed, restarts the dashboard if it was open, and runs on the new version. It leaves an install alone if its files were edited, it's on another branch, or its history diverged, and tells you in a notification; a failed update returns to the previous version and the run still happens. Update right away with `.venv/bin/socialmgr update` in the folder, turn it off with `SOCIALMGR_RUN__AUTO_UPDATE=false` in `.env`, or paste the install command again (which also re-checks every setting). New MCP tools appear in Claude Code sessions started after the update.

The command runs [`scripts/bootstrap.sh`](scripts/bootstrap.sh) from this repository; read it first if you like. Options after `--` go to the installer, for example `... bootstrap.sh)" -- --reconfigure`.

### Trying it next to your own install

To test the installer on a Mac that already runs Social Manager (before sharing it, say), give it an instance name:

```sh
SOCIALMGR_INSTANCE=test /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/GemovicNemanja/socials-manager/main/scripts/bootstrap.sh)"
```

It installs into `~/socials-manager-test` with its own app ("Social Manager (test)"), daily run, MCP server (`socialmgr-test`), dashboard port (8766) and backup folder, and never changes the main install. Connecting X needs port 8765 for a moment (the callback registered in your X app), so it offers to pause your running Social Manager and restarts it right after. X keeps one sign-in per account per X app, so connecting the test install with your own account signs the main install out: afterwards run `.venv/bin/socialmgr connect` in `~/socials-manager` (its next run would otherwise stop and notify you). To remove the test install:

```sh
~/socials-manager-test/.venv/bin/socialmgr uninstall && rm -rf ~/socials-manager-test
```

### By hand

The installer runs these steps; use them to see or redo one.

1. **Tools:** [uv](https://docs.astral.sh/uv/), Node 24 and [pnpm](https://pnpm.io/), and [Claude Code](https://claude.com/claude-code), installed and signed in. Runs label new posts with it (headless `claude -p --model haiku`, on your own subscription, no API key). Without it, runs still work; the briefing says labels are pending and the next run retries.
2. **Install:**

   ```sh
   git clone https://github.com/GemovicNemanja/socials-manager.git ~/socials-manager && cd ~/socials-manager
   uv sync
   (cd web && pnpm install && pnpm build)
   ```

   Keep the folder out of iCloud's Desktop & Documents (see Troubleshooting). Run every `socialmgr` command from the repo folder: `.env` and the default `data/` folder are read from the current directory.
3. **X developer app**, in the X developer portal: create an app; under **User authentication settings** choose **OAuth 2.0**, app type **Native App** (a public client, no secret), permissions **Read**; callback URI `http://127.0.0.1:8765/auth/x/callback` (any website URL you own, your X profile is fine); copy the **OAuth 2.0 Client ID** (no secret, API key or bearer token needed). Buy API credits and **set a spending limit**: the X API bills per resource read.
4. **Settings:** `uv run socialmgr setup` asks for them and writes `.env` (or copy `.env.example` to `.env` and set `SOCIALMGR_ACCOUNT__HANDLE`, `SOCIALMGR_ACCOUNT__TZ`, `SOCIALMGR_X__CLIENT_ID`, `SOCIALMGR_PLUGINS__PROVIDERS=["x"]` and `SOCIALMGR_BACKUP_DIR`). `.env.example` lists every setting with a comment. Environment variables override `.env`; nested settings use `__`. `.env` is never committed.
5. **Connect:** `uv run socialmgr connect` opens X in your browser, waits for you to approve (5 minutes), checks that the account matches `SOCIALMGR_ACCOUNT__HANDLE` and stores the tokens. It listens on port 8765, so stop the server first (`uv run socialmgr stop`). If a run ever says to reconnect, run it again.
6. **MCP, the app and the daily run:** `uv run socialmgr setup` does all three; see below for each by hand.

## Daily use

### The daily run

The installer schedules it (a launchd job on your Mac), and it survives restarts. If the Mac is asleep at that time, the run starts when it wakes; if it was off or logged out, the run starts at your next login. Either way it waits for the internet first and never runs twice for the same day's slot. If a run fails (X needs reconnecting, say), a notification tells you. To see, move or remove it:

```sh
uv run socialmgr schedule              # when it runs; its log is data/logs/daily-run.log
uv run socialmgr schedule --at 07:30
uv run socialmgr schedule --off
uv run socialmgr run                   # run now, by hand
```

In order: refresh access and collect posts, metrics and followers → check X's published ranker parameters (`param.rs` in `xai-org/x-algorithm`) for changes → match new posts to planned posts → label → freeze forecasts for posts seen for the first time → score posts that reached 48 hours → refit the maturity curve → write the briefing (printed at the end) → back up.

Daily is the target, but skipped days are fine: posts are still captured and scored at the next run. A post is flagged `late_maturity` only if no run captures it between 48 hours and 14 days old. A second run on the same UTC day isn't billed again for what it already read.

**Cost:** about $5 a month of X credit at daily runs and 3 posts a day (plan §5); one run is roughly $0.05–0.20. Collection stops when the month's spend reaches `SOCIALMGR_MONTHLY_CAP_USD` (default $15).

### The post watch

Between daily runs, a second job checks every 15 minutes while the Mac is awake (missed while it sleeps, it checks once on wake). When you've posted without planning it first, it:

- freezes the post's forecast within minutes and shows a notification with its expected range. It's the same forecast the next daily run would freeze, made only from data before the post, so planning first still matters for experiments but not for honest scoring;
- records early readings of each post under 48 hours old as it passes 15 minutes, 1, 3, 6, 12 and 24 hours, which the after-posting estimates and post autopsies use.

It reads only posts from the last 48 hours and skips the follower list. X bills reading the same post only once a day, so the watch adds almost nothing to X spend. A check that finds nothing leaves no trace. It never runs while a daily run is going, and a daily run waits for a check to finish. `uv run socialmgr watch` checks by hand. To change how often it runs, set `SOCIALMGR_RUN__WATCH_MINUTES` in `.env` (0 turns it off); the next daily run applies it. Installs made before the watch existed get it from their next daily run. Its log is `data/logs/watch.log`.

### The web app

Open the **Social Manager** app (Spotlight, or `~/Applications`). It starts the server in the background if needed and opens http://127.0.0.1:8765. From Terminal:

```sh
uv run socialmgr launch      # the same as opening the app
uv run socialmgr stop        # stop the background server
uv run socialmgr serve       # or run the server in the foreground
```

- **Overview:** KPIs against their expected ranges, followers with their forecast band, recent posts, model health, spend.
- **Posts:** every post with its frozen range, outcome and labels (posts under 48 hours show a provisional estimate); click a row for the detail drawer.
- **Experiments:** running, suggested and concluded experiments with readouts and approvals.
- **Account:** follower tiles and funnel, followers against their frozen forecast, how past follower forecasts landed, your goal (**Set goal**: a follower count by a date up to 90 days ahead, or 48h impressions per post), and the next posts.
- **Forecasts:** the model card, the latest promotion review and its gates, calibration of the last 63 originals, drift monitors and alarms to acknowledge, and changes that can shift performance.

### Plan a post

```sh
uv run socialmgr plan --at "2026-11-26T09:30" --text "Draft text"
```

Freezes the forecast now, before the post exists; a later run matches it to the real post (same text, or within 30 minutes) and scores it. Times without an offset are in your `SOCIALMGR_ACCOUNT__TZ`. Near-duplicates of earlier posts are refused; posts within 3 hours of each other are a warning (`--force` accepts it). `--type` is `original`, `quote`, `reply` or `self_reply`.

### Day-1 probes

```sh
uv run socialmgr probe
```

Run it on your first day and again about a day later (the second run checks the follower list order against the first). It reports the timeline rate limit, the follower order and whether X's analytics endpoint is available; reports are saved under `data/probes/`.

## Public journal

A static site of your account growing in public (Journal, weekly entries, Experiments, Method), published to GitHub Pages from a separate public repository.

```sh
uv run socialmgr journal draft --week 0     # writes data/journal/entries/week-00.md (the plan)
# edit it; replace every TODO with your own words
uv run socialmgr serve                      # preview at http://127.0.0.1:8765/journal/ (drafts marked)
uv run socialmgr journal publish --week 0   # marks it published and pushes the site
uv run socialmgr journal status
```

Set the public repository in `.env` once (create it on GitHub first and turn on Pages for its `main` branch):

```sh
SOCIALMGR_JOURNAL__REPO=git@github.com-personal:you/growing-in-public.git
SOCIALMGR_JOURNAL__SITE_URL=https://you.github.io/growing-in-public/
```

After the first publish, every daily run refreshes the public numbers (followers, scored posts, hit rate, experiments). Weekly entries go public only when you publish them, and drafts never leave your Mac. Agents can draft entries (`draft_journal_entry`) but can't publish.

## Using it from Claude Code (MCP)

The installer registers the server for every folder on your Mac. By hand:

```sh
claude mcp add --scope user socialmgr -- uv run --quiet --directory /path/to/socials-manager socialmgr mcp
```

Tools: `get_briefing`, `start_run`, `get_run_status`, `get_posts`, `get_post`, `get_forecast` (frozen, or a draft for a post you might write), `register_planned_post`, `get_schedule`, `set_label`, `get_account_overview`, `export_data`; experiments (`get_experiments`, `get_experiment`, `power_check`, `propose_experiment`, `register_slots`, `schedule_experiment`, `amend_experiment`, `stop_experiment`, `get_readout`, `list_approvals`); followers, goals and the model (`get_follower_forecast`, `set_goal`, `model_status`, `get_calibration`, `get_monitors`, `acknowledge_alarm`); the journal (`get_journal`, `draft_journal_entry`). Resources: `socialmgr://briefing/latest`, `socialmgr://model/card`. Prompts: `weekly_review` ("summarise last week against the forecasts") and `plan_next_week` (draft forecasts, then freeze the ones you confirm).

Try: *"Use the socialmgr weekly_review prompt"*, *"How did my posts do this week?"*, *"Plan three posts for next week and freeze their forecasts."* No tool can post, like, reply or follow on X, change a frozen forecast or approve anything.

## Agent skills

Six skills give your agent a complete workflow for the common jobs. The installer adds them for every Claude Code folder (`~/.claude/skills`), and each daily run keeps them current. Type the name in Claude Code, or just ask for the job in plain words:

| Skill | Use it to |
|---|---|
| `/plan-post` | get a post ready: its expected range, variants compared, the experiment arm that applies, then freeze the forecast before you post |
| `/weekly-review` | see last week against the forecasts, every experiment's progress, the surprises and next week's plan |
| `/post-autopsy` | understand why one post did better or worse than expected, and turn the question into an experiment |
| `/examine-experiments` | find out what works for your account: what is confirmed, promising, unclear or too early, and what to test next |
| `/growth-check` | get a growth report: followers against forecast and goal, reach, cadence, calibration, model, spend |
| `/social-manager-help` | fix or explain the install: missing tools, X sign-in, missed runs, the dashboard, updates, backups |

Every skill reads before it writes, quotes record ids (`post:12`) so you can check its numbers, and asks before it freezes, proposes or registers anything. `uv run socialmgr skills` installs or updates them by hand; `uv run socialmgr skills --off` removes them. A skill of the same name that you wrote yourself is never touched. The skills live in [`skills/`](skills/); Wonder's shared agent commands carry the same six, so edit both when one changes.

## Other agent apps (Cursor, Codex)

The installer connects Claude Code. To give Cursor or Codex the same tools, add the server to the app's MCP settings, with your own paths (`which uv` shows uv's):

- **Cursor**, `~/.cursor/mcp.json`:

  ```json
  {
    "mcpServers": {
      "socialmgr": {
        "command": "/Users/you/.local/bin/uv",
        "args": ["run", "--quiet", "--directory", "/Users/you/socials-manager", "socialmgr", "mcp"]
      }
    }
  }
  ```

- **Codex**, `~/.codex/config.toml`:

  ```toml
  [mcp_servers.socialmgr]
  command = "/Users/you/.local/bin/uv"
  args = ["run", "--quiet", "--directory", "/Users/you/socials-manager", "socialmgr", "mcp"]
  ```

Restart the app afterwards. The skills above are Claude Code's; in Cursor and Codex, ask for the same jobs in plain words.

## Your data, and backups

Nothing in Social Manager deletes your history. Frozen forecasts and their draws, scores, metric snapshots, experiment protocols and assignments, model reviews, nowcasts, monitor states, follower forecasts and scores, and goal statuses are append-only: database triggers reject any update or delete. Re-running the installer only upgrades the database (migrations add, never drop).

Every run writes a full backup of the database to `SOCIALMGR_BACKUP_DIR` (default `data/backups`) and mirrors the journal's markdown (weekly entries, experiment notes) into `<backups>/journal`, which only adds and updates files. Old backups are thinned: one a day for 14 days, one a week for 12 weeks, then **one a month for good** (`SOCIALMGR_RUN__BACKUP_KEEP_DAILY`, `SOCIALMGR_RUN__BACKUP_KEEP_WEEKLY`, `SOCIALMGR_RUN__BACKUP_KEEP_MONTHLY_FOREVER`). By hand:

```sh
uv run socialmgr backup
uv run socialmgr restore <backup file>    # backs up the current database, then replaces it after an integrity check
```

For analysis outside the app: `export_data` (MCP) or the SQLite file itself (`data/socialmgr.sqlite3`; open it read-only).

## Trying it with fake data

The fixture simulates daily runs over a fake account. Keep it in its own data folder and force the fake provider, so it never touches your real data or X:

```sh
export SOCIALMGR_DATA_DIR=demo-data SOCIALMGR_PLUGINS__PROVIDERS='["fake_owner"]'
uv run socialmgr fixture
uv run socialmgr serve
```

## Configuration and extending

Settings come from `SOCIALMGR_`-prefixed environment variables or `.env` (`socialmgr/core/config.py` has them all). Providers, the prior source, models and the labeller are chosen by name (`SOCIALMGR_PLUGINS__...`): a built-in (`x`, `fake_owner`, `fake_public`, `hand_set`, `nb2`, `trailing_median`, `claude_code`, `anthropic_api`, `none`) or a `module:attribute` path to your own implementation of the interfaces in `socialmgr/core/interfaces.py`.

To label through the Anthropic API instead of Claude Code: `uv sync --extra api`, then `SOCIALMGR_PLUGINS__LABELER=anthropic_api` and `SOCIALMGR_ANTHROPIC_API_KEY`.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'socialmgr'` from `uv run socialmgr`.** macOS marked the virtualenv's `.pth` files hidden, and Python 3.13 skips hidden `.pth` files. This happens when the repository sits in a folder iCloud syncs (Desktop & Documents): iCloud hides and evicts files inside `.venv`, and it can evict or conflict-copy the SQLite database too. Keep both out of sync (iCloud skips folders ending in `.nosync`):

  ```sh
  rm -rf .venv && mkdir .venv.nosync && ln -s .venv.nosync .venv
  mv data data.nosync && ln -s data.nosync data
  mv .env .env.nosync && ln -s .env.nosync .env   # keeps your X credentials out of iCloud too
  uv sync
  ```

  Outside iCloud, `chflags nohidden .venv/lib/python3.13/site-packages/*.pth` is enough.
- **"Run `socialmgr connect`" in a briefing.** X refused the stored sign-in (revoked, or unused for too long). Run `socialmgr connect` again; nothing else is lost.
- **One install per account.** X refresh tokens are single-use: don't run two copies of the same data folder (for example a second checkout with a copied `data/`), or one will sign the other out.

## Development

```sh
scripts/check.sh --fast      # lint, format, types, tests, schema freshness, web build
scripts/check.sh             # the same plus the Playwright end-to-end tests; run before committing
```

The end-to-end tests pin the handle, time zone, labeller and data folders but not the provider. If your `.env` sets `SOCIALMGR_PLUGINS__PROVIDERS=["x"]`, override it for the check: `SOCIALMGR_PLUGINS__PROVIDERS='["fake_owner"]' scripts/check.sh`.

`CLAUDE.md` has the definition of done and the conventions. After an API change: `uv run socialmgr openapi`, then `cd web && pnpm gen:api`.

## License

[MIT](LICENSE). Use it, change it, build on it; keep the copyright notice.
