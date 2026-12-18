"""The post watch: new posts get their forecast within minutes, early readings are kept at a few
ages, and watch runs never stand in for a full run."""

import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from socialmgr.core.config import PluginConfig, RunConfig, Settings
from socialmgr.core.types import CollectionRequest
from socialmgr.db import migrate
from socialmgr.db.models import Forecast, MetricSnapshot, Post, Run
from socialmgr.db.session import make_engine, session_factory
from socialmgr.providers.x.provider import XOwnerProvider
from socialmgr.services import pipeline, runs
from socialmgr.services.plugins import load_plugins
from socialmgr.setup import catchup, macos
from socialmgr.setup.names import Names
from tests.conftest import make_settings
from tests.x_fakes import NOW, OWN_ID, FakeX, respond, tweet, x_settings

T0 = datetime(2026, 11, 1, 6, 0, tzinfo=UTC)
QUARTER = timedelta(minutes=15)


def _settings(tmp_path: Path) -> Settings:
    return make_settings(
        tmp_path, plugins=PluginConfig(labeler="none"), run=RunConfig(regime_check=False, backup=False)
    )


def _factory(settings: Settings) -> sessionmaker[Session]:
    engine = make_engine(settings)
    migrate.upgrade(engine)
    return session_factory(engine)


def _watch_until_new_post(
    session: Session, settings: Settings, plugins: Any, start: datetime
) -> tuple[datetime, runs.WatchOutcome]:
    t = start
    for _ in range(4 * 24):
        t += QUARTER
        outcome = runs.watch_now(session, settings, plugins, clock=lambda t=t: t)
        assert outcome.status == "done", outcome.detail
        if outcome.new_posts:
            return t, outcome
    raise AssertionError("the fake account posted nothing in a day")


def test_watch_freezes_the_forecast_the_next_full_run_would_have(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    plugins = load_plugins(settings)
    with _factory(settings)() as session:
        full = runs.execute(session, settings, plugins, clock=lambda: T0)
        found_at, outcome = _watch_until_new_post(session, settings, plugins, T0)

        post = outcome.new_posts[0]
        assert post.forecast is not None and post.q10 is not None and post.q90 is not None
        assert post.q10 <= (post.q50 or 0) <= post.q90
        forecast = session.get(Forecast, int(post.forecast.split(":")[1]))
        assert forecast is not None and forecast.kind in ("as_of", "prior_only_uncalibrated")
        # Its snapshot is the last full run, never a watch: the same manifest a full run would build.
        assert forecast.snapshot_run_id == full.run_id
        row = session.get(Post, post.post_id)
        assert row is not None
        expected = pipeline.build_manifest(session, settings.workspace_id, row)
        assert {k: v for k, v in forecast.input_manifest.items() if k in expected} == expected

        # The next full run keeps it: one forecast per post, no second freeze.
        runs.execute(session, settings, plugins, clock=lambda: T0 + timedelta(days=1))
        count = session.scalar(select(func.count()).where(Forecast.subject == f"post:{post.post_id}"))
        assert count == 1
        assert found_at < T0 + timedelta(days=1)


def test_watch_keeps_early_readings_only_as_posts_pass_capture_ages(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    plugins = load_plugins(settings)
    with _factory(settings)() as session:
        runs.execute(session, settings, plugins, clock=lambda: T0)
        found_at, outcome = _watch_until_new_post(session, settings, plugins, T0)
        post_id = outcome.new_posts[0].post_id
        t = found_at
        for _ in range(4 * 7):  # seven more hours of 15-minute checks
            t += QUARTER
            runs.watch_now(session, settings, plugins, clock=lambda t=t: t)
        ages = sorted(
            a / 3600
            for a in session.scalars(select(MetricSnapshot.age_s).where(MetricSnapshot.post_id == post_id))
        )
        # The first sighting, then one reading as each of 1h, 3h and 6h passes (0.25h if first seen
        # before it), never one per check (that would be 29).
        assert 3 <= len(ages) <= 5, ages
        assert any(1 <= a < 1.25 for a in ages) and any(6 <= a < 6.25 for a in ages)


def test_a_watch_that_finds_nothing_leaves_no_run(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    plugins = load_plugins(settings)
    with _factory(settings)() as session:
        runs.execute(session, settings, plugins, clock=lambda: T0)
        before = session.scalar(select(func.count()).select_from(Run))
        outcome = runs.watch_now(session, settings, plugins, clock=lambda: T0)  # nothing has changed
        assert outcome.status == "done" and not outcome.new_posts and outcome.snapshots == 0
        assert session.scalar(select(func.count()).select_from(Run)) == before


def test_watch_runs_never_count_as_full_runs(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    plugins = load_plugins(settings)
    with _factory(settings)() as session:
        full = runs.execute(session, settings, plugins, clock=lambda: T0)
        found_at, _ = _watch_until_new_post(session, settings, plugins, T0)
        assert session.scalar(select(func.count()).where(Run.trigger == "watch")) >= 1
        last = pipeline.last_finished_run(session, settings.workspace_id)
        assert last is not None and last.id == full.run_id
        assert not catchup.ran_since(session, settings.workspace_id, found_at - timedelta(minutes=1))

        # A failed watch is never resumed by the next full run.
        failed = pipeline.start_run(session, settings, trigger="watch", cutoff=found_at, now=found_at)
        failed.status = "failed"
        session.commit()
        assert runs.unfinished_run(session, settings.workspace_id) is None
        nxt = runs.execute(session, settings, plugins, clock=lambda: T0 + timedelta(days=1))
        assert not nxt.resumed and nxt.run_id != failed.id


def test_watch_skips_before_the_first_full_run_and_while_a_run_holds_the_lock(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    plugins = load_plugins(settings)
    with _factory(settings)() as session:
        first = runs.watch_now(session, settings, plugins, clock=lambda: T0)
        assert first.status == "skipped" and "first full run" in first.detail
        runs.execute(session, settings, plugins, clock=lambda: T0)
        with runs.run_lock(settings):
            busy = runs.watch_now(session, settings, plugins, clock=lambda: T0 + QUARTER)
        assert busy.status == "skipped" and "in progress" in busy.detail


def test_a_full_run_waits_for_a_watch_to_finish(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    held = threading.Event()

    def hold() -> None:
        with runs.run_lock(settings):
            held.set()
            time.sleep(1.0)

    holder = threading.Thread(target=hold)
    holder.start()
    held.wait()
    with pytest.raises(runs.RunInProgress), runs.run_lock(settings):
        pass
    started = time.monotonic()
    with runs.run_lock(settings, wait_s=10):
        waited = time.monotonic() - started
    holder.join()
    assert 0.2 < waited < 5


def test_x_provider_watch_reads_recent_posts_only(settings: Settings) -> None:
    tl = f"/2/users/{OWN_ID}/tweets"
    fake = FakeX().on(
        tl, respond({"data": [tweet("2", NOW - timedelta(hours=2))], "meta": {"result_count": 1}})
    )  # no /users/me or followers route: calling either fails the test
    provider = XOwnerProvider(
        x_settings(settings), http=fake.client(), tokens=lambda account_id: "tok", clock=lambda: NOW
    )
    from tests.test_x_provider import _ref

    batch = provider.collect(
        CollectionRequest(
            accounts=(_ref(),), since=None, until=NOW, lookback=timedelta(hours=48), include_followers=False
        )
    )
    assert fake.paths() == [tl]
    assert dict(fake.calls[0].url.params)["start_time"] == "2026-11-23T06:00:00Z"
    assert batch.accounts == () and [p.external_id for p in batch.posts] == ["2"]
    assert [b.resource for b in batch.billable] == ["post:2"]


def test_watch_job_follows_the_daily_run_and_the_setting(tmp_path: Path) -> None:
    agents, repo, names = tmp_path / "LaunchAgents", tmp_path / "repo", Names()
    assert macos.sync_watch(repo, 15, agents, load=False, names=names) is None  # no daily run: no watch
    macos.schedule(repo, macos.DailyRun(9, 0), agents, load=False, names=names)
    assert macos.sync_watch(repo, 15, agents, load=False, names=names) == "installed"
    assert macos.watch_scheduled(agents, names) == 15
    plist = macos.watch_plist(repo, 15, names)
    assert plist["StartInterval"] == 900 and plist["ProgramArguments"][-1] == "watch"
    assert macos.sync_watch(repo, 15, agents, load=False, names=names) is None
    assert macos.sync_watch(repo, 30, agents, load=False, names=names) == "changed"
    assert macos.sync_watch(repo, 0, agents, load=False, names=names) == "removed"
    assert macos.watch_scheduled(agents, names) is None
    assert Names("test").watch_label == "local.socialmgr.watch.test"


def test_the_daily_run_installs_the_watch_on_an_existing_install(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Installs from before the watch get it from their next daily run, without reinstalling."""
    import subprocess
    import sys

    from typer.testing import CliRunner

    from socialmgr.cli import app
    from socialmgr.setup.wizard import APP_ROOT

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SOCIALMGR_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("SOCIALMGR_RUN__AUTO_UPDATE", "false")
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(runs, "run_now", lambda *_a, **_k: [])
    monkeypatch.setattr(catchup, "wait_for_network", lambda: True)
    launchctl: list[tuple[str, ...]] = []
    monkeypatch.setattr(
        macos, "_launchctl", lambda *a: launchctl.append(a) or subprocess.CompletedProcess(a, 0)
    )
    macos.schedule(APP_ROOT, macos.DailyRun(0, 0), load=False)  # an install with only the daily run

    result = CliRunner().invoke(app, ["run", "--scheduled", "00:00"])
    assert result.exit_code == 0, result.output
    assert macos.watch_scheduled() == 15 and "Post watch installed" in result.output
    assert launchctl[-1][0] == "bootstrap" and launchctl[-1][-1].endswith("local.socialmgr.watch.plist")


def test_watch_command_notifies_for_new_originals_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    from socialmgr.cli import app

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SOCIALMGR_DATA_DIR", str(tmp_path / "data"))
    found = runs.WatchOutcome(
        "done",
        new_posts=(
            runs.NewPost(7, "original", "forecast:40", True, 12.0, 90.0, 610.0),
            runs.NewPost(8, "reply", "forecast:41", True, 0.0, 2.0, 19.0),
        ),
    )
    monkeypatch.setattr(runs, "watch_now", lambda *_a, **_k: found)
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(
        macos, "notify", lambda title, message, run=None: sent.append((title, message)) or True
    )

    result = CliRunner().invoke(app, ["watch"])
    assert result.exit_code == 0, result.output
    assert (
        "new original post:7, forecast:40: Expected 12 to 610 impressions at 48 hours (median 90)"
        in result.output
    )
    assert sent == [
        (
            "Social Manager: new post",
            "Expected 12 to 610 impressions at 48 hours (median 90); an early, generic range.",
        )
    ]  # the reply is logged, not notified

    monkeypatch.setattr(
        runs, "watch_now", lambda *_a, **_k: runs.WatchOutcome("failed", "collect: X refused")
    )
    failed = CliRunner().invoke(app, ["watch"])
    assert failed.exit_code == 1 and len(sent) == 1  # failures are logged; the daily run notifies
