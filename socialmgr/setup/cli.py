"""CLI commands for setup, the app launcher and the daily-run schedule."""

import webbrowser
from pathlib import Path
from typing import Annotated

import typer

from socialmgr.core.config import Settings
from socialmgr.setup import claude_code, macos, server, skills, wizard
from socialmgr.setup.names import Names


def _sync_watch(repo: Path, settings: Settings) -> None:
    """Install, change or remove the post watch to match the settings; never fails the caller."""
    try:
        change = macos.sync_watch(repo, settings.run.watch_minutes, names=Names(settings.instance))
    except (OSError, RuntimeError) as exc:
        typer.echo(f"Couldn't set up the post watch: {exc}", err=True)
        return
    if change:
        typer.echo(f"Post watch {change}.")


def _refresh_skills(repo: Path) -> None:
    """Bring installed agent skills up to date; never fails the caller."""
    try:
        result = skills.refresh(repo)
    except OSError as exc:
        typer.echo(f"Couldn't update the agent skills: {exc}", err=True)
        return
    if result and (result.added or result.updated or result.removed):
        typer.echo("Agent skills updated: " + ", ".join(result.added + result.updated + result.removed))


def register(app: typer.Typer) -> None:
    @app.command()
    def setup(
        handle: Annotated[str | None, typer.Option(help="Your X handle, e.g. @your_name")] = None,
        tz: Annotated[str | None, typer.Option(help="IANA time zone (default: this Mac's)")] = None,
        premium: Annotated[bool | None, typer.Option("--premium/--no-premium", help="X Premium")] = None,
        client_id: Annotated[str | None, typer.Option(help="Your X app's OAuth 2.0 Client ID")] = None,
        backup_dir: Annotated[str | None, typer.Option(help="Folder for backups")] = None,
        run_at: Annotated[str | None, typer.Option(help="Daily run time, 24h local, e.g. 09:00")] = None,
        connect: Annotated[bool, typer.Option(help="Connect X in the browser")] = True,
        mcp: Annotated[bool, typer.Option(help="Register the MCP server with Claude Code")] = True,
        agent_skills: Annotated[
            bool, typer.Option("--skills/--no-skills", help="Install the agent skills for Claude Code")
        ] = True,
        mac_app: Annotated[bool, typer.Option("--app/--no-app", help="Write the Social Manager app")] = True,
        schedule: Annotated[bool, typer.Option(help="Install the daily run")] = True,
        first_run: Annotated[bool, typer.Option(help="Offer the first collection at the end")] = True,
        reconfigure: Annotated[bool, typer.Option(help="Ask every question again")] = False,
        yes: Annotated[bool, typer.Option("--yes", "-y", help="Never prompt; given or kept values")] = False,
        uv: Annotated[str | None, typer.Option(hidden=True)] = None,
        repo: Annotated[Path, typer.Option(hidden=True)] = wizard.APP_ROOT,
        applications: Annotated[Path | None, typer.Option(hidden=True)] = None,
        launch_agents: Annotated[Path | None, typer.Option(hidden=True)] = None,
        skills_dir: Annotated[Path | None, typer.Option(hidden=True)] = None,
        load_agent: Annotated[bool, typer.Option(hidden=True)] = True,
        instance: Annotated[
            str | None,
            typer.Option(envvar="SOCIALMGR_INSTANCE", help="Name a separate side-by-side install, e.g. test"),
        ] = None,
    ) -> None:
        """Set this Mac up (re-runnable): settings, X connection, Claude Code + MCP, app, daily run."""
        opts = wizard.Options(
            repo=repo.resolve(),
            uv=uv,
            handle=handle,
            tz=tz,
            premium=premium,
            client_id=client_id,
            backup_dir=backup_dir,
            run_at=run_at,
            connect=connect,
            mcp=mcp,
            skills=agent_skills,
            app=mac_app,
            schedule=schedule,
            first_run=first_run,
            reconfigure=reconfigure,
            yes=yes,
            applications=applications,
            launch_agents=launch_agents,
            skills_dir=skills_dir,
            load_agent=load_agent,
            instance=instance,
        )
        try:
            raise typer.Exit(wizard.run_setup(opts))
        except ValueError as exc:
            typer.secho(str(exc), fg=typer.colors.RED, err=True)
            raise typer.Exit(2) from exc

    @app.command()
    def launch(
        no_browser: Annotated[bool, typer.Option("--no-browser", help="Start only")] = False,
    ) -> None:
        """Open the dashboard, starting the server in the background if it isn't running."""
        settings = Settings()
        opener = (lambda _u: None) if no_browser else webbrowser.open
        try:
            typer.echo(server.launch(settings, opener))
        except RuntimeError as exc:
            typer.secho(str(exc), fg=typer.colors.RED, err=True)
            raise typer.Exit(1) from exc

    @app.command()
    def stop() -> None:
        """Stop the background server the Social Manager app started."""
        typer.echo("Stopped." if server.stop(Settings()) else "No background server was running.")

    @app.command("schedule")
    def schedule_cmd(
        at: Annotated[str | None, typer.Option(help="Daily run time, 24h local, e.g. 09:00")] = None,
        off: Annotated[bool, typer.Option("--off", help="Remove the daily run")] = False,
    ) -> None:
        """Show, set or remove the daily run and the post watch (launchd jobs on this Mac)."""
        settings = Settings()
        names = Names(settings.instance)
        if off:
            removed = macos.unschedule(names=names)
            macos.unschedule_watch(names=names)
            typer.echo("Daily run and post watch removed." if removed else "No daily run was scheduled.")
            return
        if at is None:
            current = macos.scheduled(names=names)
            typer.echo(
                f"Daily run at {current.hour:02d}:{current.minute:02d}; log: data/logs/daily-run.log"
                if current
                else "No daily run scheduled. Set one with: socialmgr schedule --at 09:00"
            )
            every = macos.watch_scheduled(names=names)
            if every:
                typer.echo(
                    f"Post watch every {every} minutes while the Mac is awake; log: data/logs/watch.log"
                )
            return
        try:
            when = wizard.parse_time(at)
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        macos.schedule(wizard.APP_ROOT, when, names=names)
        macos.sync_watch(wizard.APP_ROOT, settings.run.watch_minutes, names=names)
        typer.echo(f"Daily run at {when.hour:02d}:{when.minute:02d} (runs on wake if the Mac was asleep).")

    @app.command()
    def uninstall(
        yes: Annotated[bool, typer.Option("--yes", "-y", help="Don't ask")] = False,
    ) -> None:
        """Remove this install's app, daily run, post watch, MCP server and agent skills (data stays)."""
        settings = Settings()
        names = Names(settings.instance)
        repo = wizard.APP_ROOT
        if not yes:
            typer.confirm(
                f"Remove {names.app_name}'s app, daily run, MCP server `{names.mcp_name}` and agent skills?",
                abort=True,
            )
        if server.stop(settings):
            typer.echo("Stopped its server.")
        typer.echo("Removed the daily run." if macos.unschedule(names=names) else "No daily run to remove.")
        if macos.unschedule_watch(names=names):
            typer.echo("Removed the post watch.")
        typer.echo("Removed the app." if macos.remove_app(names=names) else "No app to remove.")
        claude = claude_code.find()
        if claude and claude_code.unregister_mcp(claude, repo, names=names):
            typer.echo(f"Removed the MCP server `{names.mcp_name}`.")
        removed = skills.remove(repo)
        if removed:
            typer.echo("Removed the agent skills: " + ", ".join(removed) + ".")
        typer.echo(f"Your data and settings are still in {repo}. Delete that folder to remove everything.")

    @app.command("skills")
    def skills_cmd(
        off: Annotated[bool, typer.Option("--off", help="Remove the agent skills")] = False,
    ) -> None:
        """Install or update the agent skills (/plan-post, /weekly-review, ...) for Claude Code."""
        repo = wizard.APP_ROOT
        if Settings().instance:
            typer.echo("A named install doesn't add agent skills; the main install provides them.")
            raise typer.Exit(1)
        if off:
            removed = skills.remove(repo)
            typer.echo("Removed: " + ", ".join(removed) if removed else "No agent skills were installed.")
            return
        result = skills.install(repo)
        typer.echo(f"Agent skills in {skills.default_dest()}: " + ", ".join(f"/{n}" for n in result.current))
        for name in result.not_ours:
            typer.echo(f"You already have a skill called {name}; left it as it is.", err=True)
        typer.echo("Start a new Claude Code session to use them.")

    @app.command("update")
    def update_cmd() -> None:
        """Update this install to the latest main now (the daily run also does this on its own)."""
        from socialmgr.setup import update

        settings = Settings()
        result = update.auto_update(wizard.APP_ROOT)
        typer.echo(f"Update: {result.summary}")
        if result.status == "updated" and server.stop(settings):
            server.start(settings)
            typer.echo("Restarted the dashboard on the new version.")
        if result.status == "updated":
            _refresh_skills(wizard.APP_ROOT)
        if result.status in ("skipped", "failed"):
            raise typer.Exit(1)
