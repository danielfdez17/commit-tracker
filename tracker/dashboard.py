"""Local page for the latest stored GitHub snapshots."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tracker.store import ROOT, connect

_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_SHOWN = 8
_LOGIN_TABLES = (
    "contribution_snapshots",
    "streak_snapshots",
    "longest_streak_snapshots",
    "language_snapshots",
    "commit_snapshots",
    "pull_request_snapshots",
    "issue_snapshots",
    "weekly_commit_snapshots",
    "yearly_contribution_snapshots",
    "public_repository_snapshots",
    "follower_snapshots",
    "following_snapshots",
    "organization_snapshots",
    "starred_repository_snapshots",
    "received_star_snapshots",
    "user_repository_snapshots",
)


@dataclass(frozen=True)
class CountSpan:
    total: int
    period_from: str
    period_to: str
    collected_at: str


@dataclass(frozen=True)
class Streak:
    days: int
    streak_from: str | None
    streak_to: str | None
    collected_at: str


@dataclass(frozen=True)
class LanguageBar:
    name: str
    color: str | None
    size: int
    share: float


@dataclass(frozen=True)
class Languages:
    repository_count: int
    collected_at: str
    languages: tuple[LanguageBar, ...]


@dataclass(frozen=True)
class WorkItem:
    repository: str
    number: int
    title: str
    url: str
    state: str
    comments: int
    updated_at: str


@dataclass(frozen=True)
class PullRequests:
    opened: int
    open_count: int
    closed_count: int
    merged_count: int
    collected_at: str
    items: tuple[WorkItem, ...]


@dataclass(frozen=True)
class Issues:
    opened: int
    open_count: int
    closed_count: int
    collected_at: str
    items: tuple[WorkItem, ...]


@dataclass(frozen=True)
class Week:
    week_start: str
    commits: int


@dataclass(frozen=True)
class Weekly:
    collected_at: str
    weeks: tuple[Week, ...]


@dataclass(frozen=True)
class YearPoint:
    year: int
    contributions: int


@dataclass(frozen=True)
class Yearly:
    collected_at: str
    years: tuple[YearPoint, ...]


@dataclass(frozen=True)
class Repositories:
    public_count: int
    source_count: int
    fork_count: int
    collected_at: str


@dataclass(frozen=True)
class Profile:
    login: str
    name: str
    avatar_url: str
    detail: str = ""


@dataclass(frozen=True)
class ProfileList:
    count: int
    collected_at: str
    profiles: tuple[Profile, ...]


@dataclass(frozen=True)
class Following:
    following: int
    user_count: int
    organization_count: int
    collected_at: str
    users: tuple[Profile, ...]
    organizations: tuple[Profile, ...]


@dataclass(frozen=True)
class FollowerChange:
    login: str
    change: str
    collected_at: str


@dataclass(frozen=True)
class Organizations:
    collected_at: str
    organizations: tuple[Profile, ...]


@dataclass(frozen=True)
class RepositoryCard:
    name_with_owner: str
    description: str
    url: str
    language: str
    stars: int
    forks: int = 0
    detail: str = ""


@dataclass(frozen=True)
class RepositoryList:
    collected_at: str
    repositories: tuple[RepositoryCard, ...]


@dataclass(frozen=True)
class ReceivedStars:
    collected_at: str
    stars: tuple[Profile, ...]


@dataclass(frozen=True)
class Dashboard:
    login: str
    contributions_last_year: CountSpan | None
    contributions_all_time: CountSpan | None
    commits_last_year: CountSpan | None
    commits_all_time: CountSpan | None
    current_streak: Streak | None
    longest_streak: Streak | None
    languages: Languages | None
    pull_requests: PullRequests | None
    issues: Issues | None
    weekly: Weekly | None
    yearly: Yearly | None
    repositories: Repositories | None
    followers: ProfileList | None
    follower_changes: tuple[FollowerChange, ...]
    following: Following | None
    organizations: Organizations | None
    starred: RepositoryList | None
    received_stars: ReceivedStars | None
    user_repositories: RepositoryList | None


def load_dashboard(login: str | None = None) -> Dashboard:
    """Read the newest stored snapshot of each collected stat."""
    connection = connect()
    try:
        resolved = login or _default_login(connection)
        return Dashboard(
            login=resolved,
            contributions_last_year=_count_span(
                connection, "contribution_snapshots", resolved, "last_year"
            ),
            contributions_all_time=_count_span(
                connection, "contribution_snapshots", resolved, "all_time"
            ),
            commits_last_year=_count_span(
                connection, "commit_snapshots", resolved, "last_year"
            ),
            commits_all_time=_count_span(
                connection, "commit_snapshots", resolved, "all_time"
            ),
            current_streak=_streak(connection, "streak_snapshots", "current_streak", resolved),
            longest_streak=_streak(
                connection, "longest_streak_snapshots", "longest_streak", resolved
            ),
            languages=_languages(connection, resolved),
            pull_requests=_pull_requests(connection, resolved),
            issues=_issues(connection, resolved),
            weekly=_weekly(connection, resolved),
            yearly=_yearly(connection, resolved),
            repositories=_repositories(connection, resolved),
            followers=_followers(connection, resolved),
            follower_changes=_follower_changes(connection, resolved),
            following=_following(connection, resolved),
            organizations=_organizations(connection, resolved),
            starred=_starred(connection, resolved),
            received_stars=_received_stars(connection, resolved),
            user_repositories=_user_repositories(connection, resolved),
        )
    finally:
        connection.close()


STYLESHEET = """
:root {
  color-scheme: light dark;
  --bg: #f4f6f8;
  --surface: #ffffff;
  --text: #1c2128;
  --muted: #5c6773;
  --line: #d8dee6;
  --accent: #1f6feb;
  --peak: #9a6700;
  --open: #9a6700;
  --closed: #59636e;
  --merged: #1f6feb;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0d1117;
    --surface: #161b22;
    --text: #e6edf3;
    --muted: #8b949e;
    --line: #30363d;
    --accent: #4493f8;
    --peak: #d4a72c;
    --open: #d4a72c;
    --closed: #8b949e;
    --merged: #4493f8;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font: 400 15px/1.45 ui-sans-serif, system-ui, sans-serif;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.panel-toggle { position: absolute; opacity: 0; pointer-events: none; }
.shell {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  min-height: 100vh;
}
.panel {
  border-right: 1px solid var(--line);
  background: var(--surface);
  padding: 18px 14px 28px;
}
.panel-button {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  margin-bottom: 14px;
  padding: 6px 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text);
  cursor: pointer;
  font: inherit;
}
.panel-button svg, .panel-item svg { width: 16px; height: 16px; flex: none; fill: currentColor; }
.panel-item {
  display: grid;
  grid-template-columns: 16px minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  padding: 7px 8px;
  border-radius: 8px;
  color: var(--text);
}
.panel-item:hover { background: var(--bg); text-decoration: none; }
.panel-item .label { color: var(--muted); font-size: 12px; }
.panel-item b { font-weight: 500; }
.panel-item .copy { min-width: 0; }
main { width: 100%; max-width: 1040px; margin: 0 auto; padding: 28px 20px 56px; }
h1 { margin: 0; font-size: 24px; font-weight: 500; }
h2 { margin: 0 0 10px; font-size: 16px; font-weight: 500; }
h2 a { color: inherit; }
p { margin: 0; }
.lede { margin: 6px 0 20px; color: var(--muted); }
.hero { display: flex; flex-wrap: wrap; gap: 28px; align-items: flex-end; margin-bottom: 8px; }
.hero .value { font-size: 40px; font-weight: 500; letter-spacing: -0.03em; line-height: 1; }
.hero .aside { font-size: 22px; font-weight: 500; line-height: 1; }
.hero .label, .when, figcaption { color: var(--muted); font-size: 12px; }
section { margin-top: 28px; }
.charts figure + figure { margin-top: 22px; }
.split { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; }
figure { margin: 0; }
svg { width: 100%; height: auto; display: block; }
svg text { fill: var(--muted); font-size: 11px; font-family: ui-sans-serif, system-ui, sans-serif; }
svg rect { fill: var(--accent); }
svg rect.peak { fill: var(--peak); }
svg line { stroke: var(--line); }
.lang {
  display: grid;
  grid-template-columns: minmax(108px, 150px) 1fr auto;
  gap: 8px;
  align-items: center;
  margin: 5px 0;
}
.lang.peak span:first-child { color: var(--peak); font-weight: 500; }
.track { height: 8px; border-radius: 4px; background: var(--line); }
.fill { height: 8px; border-radius: 4px; }
.also { margin-top: 8px; color: var(--muted); }
.stack { display: flex; height: 10px; border-radius: 5px; overflow: hidden; background: var(--line); }
.stack i { display: block; height: 10px; }
.legend { display: flex; flex-wrap: wrap; gap: 12px 16px; margin: 8px 0 0; padding: 0; list-style: none; }
.legend li { display: flex; align-items: center; gap: 6px; }
.swatch { width: 8px; height: 8px; border-radius: 2px; background: var(--swatch); }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 8px; }
.filters input { position: absolute; opacity: 0; pointer-events: none; }
.filters label {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 2px 10px;
  color: var(--muted);
  cursor: pointer;
  font-size: 13px;
}
.work-recent, .work-active { margin: 0; padding: 0; list-style: none; }
.work-active { display: none; }
.work-item { padding: 8px 0; border-top: 1px solid var(--line); }
.work-item a { color: var(--text); }
.work-meta { color: var(--muted); font-size: 12px; }
.people { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 8px; margin-top: 8px; }
.person {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 8px;
  align-items: center;
  padding: 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: inherit;
}
.person:hover { text-decoration: none; border-color: var(--accent); }
.person img { width: 40px; height: 40px; border-radius: 50%; background: var(--line); }
.person .name { display: block; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.person .tag, .person .detail { display: block; color: var(--muted); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.columns { display: grid; gap: 28px; }
.repos { display: grid; gap: 8px; margin-top: 8px; }
.repo {
  display: block;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: inherit;
}
.repo:hover { text-decoration: none; border-color: var(--accent); }
.repo .name { display: block; font-weight: 500; }
.repo .meta, .repo .detail { display: block; color: var(--muted); font-size: 12px; }
.panel-toggle:not(:checked) ~ .shell { grid-template-columns: 64px minmax(0, 1fr); }
.panel-toggle:not(:checked) ~ .shell .panel .copy,
.panel-toggle:not(:checked) ~ .shell .panel .count,
.panel-toggle:not(:checked) ~ .shell .panel-button span { display: none; }
.panel-toggle:not(:checked) ~ .shell .panel-item { grid-template-columns: 16px; justify-content: center; }
.work:has(#pr-active:checked) .work-recent,
.work:has(#issue-active:checked) .work-recent { display: none; }
.work:has(#pr-active:checked) .work-active,
.work:has(#issue-active:checked) .work-active { display: block; }
.work:has(#pr-recent:checked) label[for="pr-recent"],
.work:has(#pr-active:checked) label[for="pr-active"],
.work:has(#issue-recent:checked) label[for="issue-recent"],
.work:has(#issue-active:checked) label[for="issue-active"] {
  color: var(--text);
  border-color: var(--accent);
}
@media (max-width: 800px) {
  .shell, .panel-toggle:not(:checked) ~ .shell { grid-template-columns: 1fr; }
  .panel { border-right: 0; border-bottom: 1px solid var(--line); }
  .split { grid-template-columns: 1fr; }
  .hero .value { font-size: 32px; }
  svg text { font-size: 20px; }
  .panel-toggle:not(:checked) ~ .shell .panel-item { grid-template-columns: 16px minmax(0, 1fr) auto; justify-content: start; }
  .panel-toggle:not(:checked) ~ .shell .panel .copy,
  .panel-toggle:not(:checked) ~ .shell .panel .count,
  .panel-toggle:not(:checked) ~ .shell .panel-button span { display: revert; }
  .panel-toggle:not(:checked) ~ .shell .panel-item,
  .panel-toggle:not(:checked) ~ .shell .panel-items { display: none; }
}
""".lstrip()


def render_dashboard(dashboard: Dashboard) -> str:
    """Return the dashboard HTML. Styles live in style.css beside the page."""
    login = _esc(dashboard.login)
    sections = [
        _hero(dashboard),
        _yearly_section(dashboard.yearly),
        _weekly_section(dashboard.weekly),
        _languages_section(dashboard.languages),
        _work_section(dashboard),
        _repository_sections(dashboard),
        _people_section(dashboard),
    ]
    body = "\n".join(section for section in sections if section)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{login} · GitHub activity</title>
<link rel="stylesheet" href="style.css">
<!-- Favicons copied from GitHub source code -->
<link rel="mask-icon" href="https://github.githubassets.com/assets/pinned-octocat-093da3e6fa40.svg" color="#000000">
<link rel="alternate icon" class="js-site-favicon" type="image/png" href="https://github.githubassets.com/favicons/favicon.png">
<link rel="icon" class="js-site-favicon" type="image/svg+xml" href="https://github.githubassets.com/favicons/favicon.svg" data-base-href="https://github.githubassets.com/favicons/favicon">
</head>
<body>
<input class="panel-toggle" type="checkbox" id="panel-toggle" checked>
<div class="shell">
  {_panel(dashboard)}
  <main>
    <h1>{login}</h1>
    <p class="lede">{login}'s GitHub activity.</p>
    {body}
  </main>
</div>
</body>
</html>
"""


def write_pages(login: str | None = None) -> tuple[Path, Path]:
    """Write the GitHub Pages files, including the profile markdown."""
    directory = ROOT / "docs"
    directory.mkdir(parents=True, exist_ok=True)
    from tracker.profile_readme import render_profile_readme

    dashboard = load_dashboard(login)
    html_path = directory / "index.html"
    css_path = directory / "style.css"
    profile_path = directory / "profile.md"
    html_path.write_text(render_dashboard(dashboard), encoding="utf-8")
    css_path.write_text(STYLESHEET, encoding="utf-8")
    profile_path.write_text(render_profile_readme(dashboard), encoding="utf-8")
    return html_path, css_path


def serve_dashboard(login: str | None = None, host: str = "127.0.0.1", port: int = 8765) -> None:
    """Serve the dashboard until interrupted."""
    write_pages(login)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if path == "/style.css":
                payload = STYLESHEET.encode()
                content_type = "text/css; charset=utf-8"
            elif path in ("/", "/index.html"):
                try:
                    payload = render_dashboard(load_dashboard(login)).encode()
                except RuntimeError as error:
                    message = str(error).encode()
                    self.send_response(500)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(message)))
                    self.end_headers()
                    self.wfile.write(message)
                    return
                content_type = "text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            return

    try:
        class Server(ThreadingHTTPServer):
            allow_reuse_address = True

        server = Server((host, port), Handler)
    except OSError as error:
        raise RuntimeError(f"Could not listen on {host}:{port}. {error.strerror}") from error
    print(f"http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def _default_login(connection) -> str:
    newest: tuple[str, str] | None = None
    for table in _LOGIN_TABLES:
        row = connection.execute(
            f"SELECT login, collected_at FROM {table} ORDER BY collected_at DESC LIMIT 1"
        ).fetchone()
        if row is None:
            continue
        if newest is None or row["collected_at"] > newest[0]:
            newest = (row["collected_at"], row["login"])
    if newest is None:
        raise RuntimeError("No snapshots are stored yet.")
    return newest[1]


def _count_span(connection, table: str, login: str, scope: str) -> CountSpan | None:
    row = connection.execute(
        f"""
        SELECT total, period_from, period_to, collected_at
        FROM {table}
        WHERE login = ? AND scope = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login, scope),
    ).fetchone()
    if row is None:
        return None
    return CountSpan(
        total=row["total"],
        period_from=row["period_from"],
        period_to=row["period_to"],
        collected_at=row["collected_at"],
    )


def _streak(connection, table: str, column: str, login: str) -> Streak | None:
    row = connection.execute(
        f"""
        SELECT {column} AS days, streak_from, streak_to, collected_at
        FROM {table}
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    return Streak(
        days=row["days"],
        streak_from=row["streak_from"],
        streak_to=row["streak_to"],
        collected_at=row["collected_at"],
    )


def _languages(connection, login: str) -> Languages | None:
    collected_at = _latest_at(connection, "language_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT language, color, bytes, share, repository_count
        FROM language_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY rank
        """,
        (login, collected_at),
    ).fetchall()
    return Languages(
        repository_count=rows[0]["repository_count"] if rows else 0,
        collected_at=collected_at,
        languages=tuple(
            LanguageBar(
                name=row["language"],
                color=row["color"],
                size=row["bytes"],
                share=row["share"],
            )
            for row in rows
        ),
    )


def _pull_requests(connection, login: str) -> PullRequests | None:
    row = connection.execute(
        """
        SELECT opened, open_count, closed_count, merged_count, collected_at
        FROM pull_request_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    return PullRequests(
        opened=row["opened"],
        open_count=row["open_count"],
        closed_count=row["closed_count"],
        merged_count=row["merged_count"],
        collected_at=row["collected_at"],
        items=_work_items(connection, "pull_request_item_snapshots", login, row["collected_at"]),
    )


def _issues(connection, login: str) -> Issues | None:
    row = connection.execute(
        """
        SELECT opened, open_count, closed_count, collected_at
        FROM issue_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    return Issues(
        opened=row["opened"],
        open_count=row["open_count"],
        closed_count=row["closed_count"],
        collected_at=row["collected_at"],
        items=_work_items(connection, "issue_item_snapshots", login, row["collected_at"]),
    )


def _work_items(connection, table: str, login: str, collected_at: str) -> tuple[WorkItem, ...]:
    rows = connection.execute(
        f"""
        SELECT repository, number, title, url, state, comments, updated_at
        FROM {table}
        WHERE login = ? AND collected_at = ?
        """,
        (login, collected_at),
    ).fetchall()
    return tuple(
        WorkItem(
            repository=row["repository"],
            number=row["number"],
            title=row["title"],
            url=row["url"],
            state=row["state"],
            comments=row["comments"],
            updated_at=row["updated_at"],
        )
        for row in rows
    )


def _weekly(connection, login: str) -> Weekly | None:
    collected_at = _latest_at(connection, "weekly_commit_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT week_start, commits
        FROM weekly_commit_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY week_start
        """,
        (login, collected_at),
    ).fetchall()
    return Weekly(
        collected_at=collected_at,
        weeks=tuple(Week(week_start=row["week_start"], commits=row["commits"]) for row in rows),
    )


def _yearly(connection, login: str) -> Yearly | None:
    collected_at = _latest_at(connection, "yearly_contribution_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT year, contributions
        FROM yearly_contribution_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY year
        """,
        (login, collected_at),
    ).fetchall()
    return Yearly(
        collected_at=collected_at,
        years=tuple(
            YearPoint(year=row["year"], contributions=row["contributions"]) for row in rows
        ),
    )


def _repositories(connection, login: str) -> Repositories | None:
    row = connection.execute(
        """
        SELECT public_count, source_count, fork_count, collected_at
        FROM public_repository_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    return Repositories(**dict(row))


def _followers(connection, login: str) -> ProfileList | None:
    row = connection.execute(
        """
        SELECT followers AS count, collected_at
        FROM follower_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    members = connection.execute(
        """
        SELECT follower_login, name, avatar_url
        FROM follower_member_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY follower_login COLLATE NOCASE
        """,
        (login, row["collected_at"]),
    ).fetchall()
    return ProfileList(
        count=row["count"],
        collected_at=row["collected_at"],
        profiles=tuple(_profile(member["follower_login"], member["name"], member["avatar_url"]) for member in members),
    )


def _following(connection, login: str) -> Following | None:
    row = connection.execute(
        """
        SELECT following, user_count, organization_count, collected_at
        FROM following_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC
        LIMIT 1
        """,
        (login,),
    ).fetchone()
    if row is None:
        return None
    members = connection.execute(
        """
        SELECT followed_login, account_type, name, avatar_url
        FROM following_member_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY followed_login COLLATE NOCASE
        """,
        (login, row["collected_at"]),
    ).fetchall()
    return Following(
        following=row["following"],
        user_count=row["user_count"],
        organization_count=row["organization_count"],
        collected_at=row["collected_at"],
        users=tuple(
            _profile(member["followed_login"], member["name"], member["avatar_url"])
            for member in members
            if member["account_type"] == "User"
        ),
        organizations=tuple(
            _profile(member["followed_login"], member["name"], member["avatar_url"])
            for member in members
            if member["account_type"] == "Organization"
        ),
    )


def _follower_changes(connection, login: str) -> tuple[FollowerChange, ...]:
    rows = connection.execute(
        """
        SELECT follower_login, change, collected_at
        FROM follower_change_snapshots
        WHERE login = ?
        ORDER BY collected_at DESC, follower_login COLLATE NOCASE
        """,
        (login,),
    ).fetchall()
    return tuple(
        FollowerChange(
            login=row["follower_login"],
            change=row["change"],
            collected_at=row["collected_at"],
        )
        for row in rows
    )


def _starred(connection, login: str) -> RepositoryList | None:
    collected_at = _latest_at(connection, "starred_repository_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT name_with_owner, description, url, language, stars
        FROM starred_repository_items
        WHERE login = ? AND collected_at = ?
        ORDER BY id
        """,
        (login, collected_at),
    ).fetchall()
    return RepositoryList(
        collected_at=collected_at,
        repositories=tuple(
            RepositoryCard(
                name_with_owner=row["name_with_owner"],
                description=row["description"],
                url=row["url"],
                language=row["language"],
                stars=row["stars"],
            )
            for row in rows
        ),
    )


def _received_stars(connection, login: str) -> ReceivedStars | None:
    collected_at = _latest_at(connection, "received_star_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT repository, stargazer_login, name, avatar_url
        FROM received_star_items
        WHERE login = ? AND collected_at = ?
        ORDER BY repository, stargazer_login
        """,
        (login, collected_at),
    ).fetchall()
    return ReceivedStars(
        collected_at=collected_at,
        stars=tuple(
            Profile(
                login=row["stargazer_login"],
                name=row["name"] or row["stargazer_login"],
                avatar_url=row["avatar_url"] or f"https://github.com/{row['stargazer_login']}.png",
                detail=row["repository"],
            )
            for row in rows
        ),
    )


def _user_repositories(connection, login: str) -> RepositoryList | None:
    collected_at = _latest_at(connection, "user_repository_snapshots", login)
    if collected_at is None:
        return None
    rows = connection.execute(
        """
        SELECT name_with_owner, description, url, language, stars, forks, is_fork, updated_at
        FROM user_repository_items
        WHERE login = ? AND collected_at = ?
        ORDER BY updated_at DESC, name_with_owner
        """,
        (login, collected_at),
    ).fetchall()
    return RepositoryList(
        collected_at=collected_at,
        repositories=tuple(
            RepositoryCard(
                name_with_owner=row["name_with_owner"],
                description=row["description"],
                url=row["url"] or f"https://github.com/{row['name_with_owner']}",
                language=row["language"],
                stars=row["stars"],
                forks=row["forks"],
                detail="fork" if row["is_fork"] else _day(row["updated_at"]),
            )
            for row in rows
        ),
    )


def _organizations(connection, login: str) -> Organizations | None:
    collected_at = _latest_at(connection, "organization_member_snapshots", login)
    if collected_at is None:
        count = _latest_at(connection, "organization_snapshots", login)
        if count is None:
            return None
        return Organizations(collected_at=count, organizations=())
    rows = connection.execute(
        """
        SELECT organization_login, role, state, name, avatar_url
        FROM organization_member_snapshots
        WHERE login = ? AND collected_at = ?
        ORDER BY organization_login COLLATE NOCASE
        """,
        (login, collected_at),
    ).fetchall()
    return Organizations(
        collected_at=collected_at,
        organizations=tuple(
            _profile(
                row["organization_login"],
                row["name"],
                row["avatar_url"],
                detail=", ".join(part for part in (row["role"], row["state"]) if part),
            )
            for row in rows
        ),
    )


def _profile(login: str, name: str | None, avatar_url: str | None, detail: str = "") -> Profile:
    return Profile(
        login=login,
        name=(name or "").strip() or login,
        avatar_url=_avatar(login, avatar_url),
        detail=detail,
    )


def _avatar(login: str, avatar_url: str | None) -> str:
    if avatar_url and avatar_url.startswith("https://"):
        return avatar_url
    return f"https://github.com/{login}.png"


def _latest_at(connection, table: str, login: str) -> str | None:
    row = connection.execute(
        f"SELECT MAX(collected_at) AS collected_at FROM {table} WHERE login = ?",
        (login,),
    ).fetchone()
    if row is None:
        return None
    return row["collected_at"]


def _panel(dashboard: Dashboard) -> str:
    items: list[str] = []
    login = dashboard.login
    if dashboard.contributions_all_time is not None:
        items.append(_panel_item("contributions", "Contributions", _num(dashboard.contributions_all_time.total), f"https://github.com/{login}"))
    if dashboard.current_streak is not None:
        items.append(_panel_item("streak", "Current streak", _days(dashboard.current_streak.days)))
    if dashboard.longest_streak is not None:
        items.append(_panel_item("streak", "Longest streak", _days(dashboard.longest_streak.days)))
    if dashboard.commits_all_time is not None:
        items.append(_panel_item("commits", "Commits", _num(dashboard.commits_all_time.total)))
    if dashboard.repositories is not None:
        items.append(_panel_item("repos", "Public repositories", _num(dashboard.repositories.public_count), f"https://github.com/{login}?tab=repositories"))
    if dashboard.pull_requests is not None:
        items.append(_panel_item("prs", "Pull requests", _num(dashboard.pull_requests.opened), "#pull-requests"))
    if dashboard.issues is not None:
        items.append(_panel_item("issues", "Issues", _num(dashboard.issues.opened), "#issues"))
    if dashboard.followers is not None:
        items.append(_panel_item("people", "Followers", _num(dashboard.followers.count), f"https://github.com/{login}?tab=followers", blank=True))
    if dashboard.following is not None:
        items.append(_panel_item("people", "Following", _num(dashboard.following.following), f"https://github.com/{login}?tab=following", blank=True))
    if dashboard.organizations is not None:
        items.append(_panel_item("orgs", "Organizations", _num(len(dashboard.organizations.organizations)), "#organizations"))
    if dashboard.user_repositories is not None:
        items.append(_panel_item("repos", "Repositories", _num(len(dashboard.user_repositories.repositories)), "#user-repositories"))
    if dashboard.starred is not None:
        items.append(_panel_item("repos", "Starred", _num(len(dashboard.starred.repositories)), "#starred"))
    if dashboard.received_stars is not None:
        items.append(_panel_item("repos", "Received stars", _num(len(dashboard.received_stars.stars)), "#received-stars"))
    return f"""
    <aside class="panel">
      <label class="panel-button" for="panel-toggle">{_icon("menu")}<span>Collected</span></label>
      <nav class="panel-items">{''.join(items)}</nav>
    </aside>
    """


def _panel_item(icon: str, label: str, value: str, href: str | None = None, blank: bool = False) -> str:
    inner = (
        f"{_icon(icon)}"
        f'<span class="copy"><span class="label">{_esc(label)}</span></span>'
        f'<b class="count">{_esc(value)}</b>'
    )
    if href is None:
        return f'<div class="panel-item">{inner}</div>'
    extra = ' target="_blank" rel="noopener noreferrer"' if blank else ""
    return f'<a class="panel-item" href="{_esc(href)}"{extra}>{inner}</a>'


def _hero(dashboard: Dashboard) -> str:
    total = dashboard.contributions_all_time
    if total is None:
        return ""
    last_year = dashboard.contributions_last_year
    extra = ""
    if last_year is not None:
        extra = (
            f'<p><span class="aside">{_num(last_year.total)}</span>'
            f'<span class="label"> last year, {_esc(last_year.period_from)}'
            f" to {_esc(last_year.period_to)}</span></p>"
        )
    return f"""
    <div class="hero">
      <p><span class="value">{_num(total.total)}</span>
      <span class="label"> contributions, {_esc(total.period_from)} to {_esc(total.period_to)}</span></p>
      {extra}
    </div>
    """


def _yearly_section(yearly: Yearly | None) -> str:
    if yearly is None or not yearly.years:
        return ""
    peak = max(year.contributions for year in yearly.years) or 1
    rows = []
    for year in yearly.years:
        width = 0 if year.contributions == 0 else max(year.contributions / peak * 100, 1.5)
        peak_class = " peak" if year.contributions == peak and peak > 0 else ""
        color = "var(--peak)" if peak_class else "var(--accent)"
        rows.append(
            f'<div class="lang{peak_class}">'
            f"<span>{year.year}</span>"
            f'<div class="track"><div class="fill" style="width:{width:.1f}%;background:{color}"></div></div>'
            f"<span>{_num(year.contributions)}</span>"
            "</div>"
        )
    total = sum(year.contributions for year in yearly.years)
    peak_year = max(yearly.years, key=lambda year: year.contributions)
    return f"""
    <section>
      <h2>Contributions per year</h2>
      <p class="when">{_num(total)} contributions. Highest year {peak_year.year}, {_num(peak_year.contributions)}.</p>
      {''.join(rows)}
    </section>
    """


def _weekly_section(weekly: Weekly | None) -> str:
    if weekly is None or not weekly.weeks:
        return ""
    series = [(week.week_start, week.commits) for week in weekly.weeks]
    total = sum(week.commits for week in weekly.weeks)
    peak = max(weekly.weeks, key=lambda week: week.commits)
    return f"""
    <section class="charts">
    <figure>
      <h2>Commits per week</h2>
      {_bars(series, aria=f"Contribution commits per week, {_num(total)} total", label_ends=True, peak=peak.commits)}
      <figcaption>Sunday-start weeks. Highest week {_esc(peak.week_start)}, {_num(peak.commits)} commits. Total {_num(total)}.</figcaption>
    </figure>
    </section>
    """


def _languages_section(languages: Languages | None) -> str:
    if languages is None or not languages.languages:
        return ""
    top = languages.languages[:10]
    rest = languages.languages[10:]
    peak = max(language.share for language in top) or 1
    rows = []
    for language in top:
        width = max(language.share / peak * 100, 0)
        rows.append(
            "<div class=\"lang\">"
            f"<span>{_esc(language.name)}</span>"
            f'<div class="track"><div class="fill" style="width:{width:.1f}%;background:{_swatch(language.color)}"></div></div>'
            f"<span>{language.share:.1f}%</span>"
            "</div>"
        )
    also = ""
    if rest:
        names = ", ".join(
            f"{_esc(language.name)} {language.share:.1f}%" for language in rest
        )
        also = f'<p class="also">Also stored: {names}</p>'
    return f"""
    <section>
      <h2>Top languages</h2>
      <p class="when">Share of bytes in {_num(languages.repository_count)} owned non-fork repositories.</p>
      {''.join(rows)}
      {also}
    </section>
    """


def _work_section(dashboard: Dashboard) -> str:
    blocks = []
    if dashboard.pull_requests is not None:
        pull_requests = dashboard.pull_requests
        blocks.append(
            '<div class="work" id="pull-requests">'
            "<h2>Pull requests</h2>"
            + _parts(
                [
                    ("Open", pull_requests.open_count, "var(--open)"),
                    ("Closed", pull_requests.closed_count, "var(--closed)"),
                    ("Merged", pull_requests.merged_count, "var(--merged)"),
                ],
                aria=f"Pull requests: {pull_requests.open_count} open, {pull_requests.closed_count} closed, {pull_requests.merged_count} merged",
            )
            + f'<p class="when">{_num(pull_requests.opened)} opened.</p>'
            + _work_lists("pr", pull_requests.items)
            + "</div>"
        )
    if dashboard.issues is not None:
        issues = dashboard.issues
        blocks.append(
            '<div class="work" id="issues">'
            "<h2>Issues opened</h2>"
            + _parts(
                [
                    ("Open", issues.open_count, "var(--open)"),
                    ("Closed", issues.closed_count, "var(--closed)"),
                ],
                aria=f"Issues: {issues.open_count} open, {issues.closed_count} closed",
            )
            + f'<p class="when">{_num(issues.opened)} opened.</p>'
            + _work_lists("issue", issues.items)
            + "</div>"
        )
    if not blocks:
        return ""
    return f'<section class="split">{"".join(blocks)}</section>'


def _work_lists(prefix: str, items: tuple[WorkItem, ...]) -> str:
    if not items:
        return ""
    recent = sorted(items, key=lambda item: item.updated_at, reverse=True)[:_SHOWN]
    active = sorted(items, key=lambda item: (item.comments, item.updated_at), reverse=True)[:_SHOWN]
    return f"""
      <div class="filters">
        <input type="radio" name="{prefix}-sort" id="{prefix}-recent" checked>
        <label for="{prefix}-recent">Most recent</label>
        <input type="radio" name="{prefix}-sort" id="{prefix}-active">
        <label for="{prefix}-active">Most activity</label>
      </div>
      {_work_list(recent, "work-recent")}
      {_work_list(active, "work-active")}
    """


def _work_list(items: list[WorkItem], css_class: str) -> str:
    rows = []
    for item in items:
        rows.append(
            '<li class="work-item">'
            f'<a href="{_esc(item.url)}" target="_blank" rel="noopener noreferrer">{_esc(item.title)}</a>'
            f'<div class="work-meta">{_esc(item.repository)} #{item.number} · {_esc(item.state)} · {_num(item.comments)} comments · {_esc(_day(item.updated_at))}</div>'
            "</li>"
        )
    return f'<ol class="{css_class}">{"".join(rows)}</ol>'


def _repository_sections(dashboard: Dashboard) -> str:
    blocks = []
    if dashboard.user_repositories is not None:
        repositories = dashboard.user_repositories.repositories
        blocks.append(
            '<section id="user-repositories"><h2>'
            f'<a href="https://github.com/{_esc(dashboard.login)}?tab=repositories" target="_blank" rel="noopener noreferrer">Repositories</a>'
            "</h2>"
            f"<p>{_num(len(repositories))}</p>"
            f"{_repository_cards(repositories)}"
            "</section>"
        )
    if dashboard.starred is not None:
        repositories = dashboard.starred.repositories
        blocks.append(
            '<section id="starred"><h2>'
            f'<a href="https://github.com/{_esc(dashboard.login)}?tab=stars" target="_blank" rel="noopener noreferrer">Starred repositories</a>'
            "</h2>"
            f"<p>{_num(len(repositories))}</p>"
            f"{_repository_cards(repositories)}"
            "</section>"
        )
    if dashboard.received_stars is not None:
        stars = dashboard.received_stars.stars
        blocks.append(
            '<section id="received-stars"><h2>Starred by others</h2>'
            f"<p>{_num(len(stars))}</p>"
            f"{_cards(stars)}"
            "</section>"
        )
    return "".join(blocks)


def _repository_cards(repositories: tuple[RepositoryCard, ...]) -> str:
    if not repositories:
        return "<p>none</p>"
    cards = []
    for repository in repositories:
        meta = []
        if repository.language:
            meta.append(repository.language)
        meta.append(f"{_num(repository.stars)} {'star' if repository.stars == 1 else 'stars'}")
        if repository.forks:
            meta.append(f"{_num(repository.forks)} forks")
        if repository.detail:
            meta.append(repository.detail)
        description = (
            f'<span class="detail">{_esc(repository.description)}</span>'
            if repository.description
            else ""
        )
        cards.append(
            f'<a class="repo" href="{_esc(repository.url)}" target="_blank" rel="noopener noreferrer">'
            f'<span class="name">{_esc(repository.name_with_owner)}</span>'
            f'<span class="meta">{_esc(" · ".join(meta))}</span>'
            f"{description}"
            "</a>"
        )
    return f'<div class="repos">{"".join(cards)}</div>'


def _people_section(dashboard: Dashboard) -> str:
    columns = []
    login = dashboard.login
    if dashboard.followers is not None:
        columns.append(
            '<div id="followers"><h2>'
            f'<a href="https://github.com/{_esc(login)}?tab=followers" target="_blank" rel="noopener noreferrer">Followers</a>'
            "</h2>"
            f"<p>{_num(dashboard.followers.count)}</p>"
            f"{_cards(dashboard.followers.profiles)}"
            f"{_change_note(dashboard.follower_changes)}"
            "</div>"
        )
    if dashboard.following is not None:
        following = dashboard.following
        columns.append(
            '<div id="following"><h2>'
            f'<a href="https://github.com/{_esc(login)}?tab=following" target="_blank" rel="noopener noreferrer">Following</a>'
            "</h2>"
            f"<p>{_num(following.following)} · {_num(following.user_count)} users, {_num(following.organization_count)} organizations</p>"
            "<p class=\"when\">Users</p>"
            f"{_cards(following.users)}"
            "<p class=\"when\">Organizations</p>"
            f"{_cards(following.organizations)}"
            "</div>"
        )
    if dashboard.organizations is not None:
        columns.append(
            '<div id="organizations"><h2>Organizations</h2>'
            f"<p>{_num(len(dashboard.organizations.organizations))} memberships</p>"
            f"{_cards(dashboard.organizations.organizations)}"
            "</div>"
        )
    if not columns:
        return ""
    return f'<section class="columns">{"".join(columns)}</section>'


def _cards(profiles: tuple[Profile, ...]) -> str:
    if not profiles:
        return "<p>none</p>"
    cards = []
    for profile in profiles:
        detail = f'<span class="detail">{_esc(profile.detail)}</span>' if profile.detail else ""
        cards.append(
            f'<a class="person" href="https://github.com/{_esc(profile.login)}" target="_blank" rel="noopener noreferrer">'
            f'<img src="{_esc(profile.avatar_url)}" alt="" width="40" height="40">'
            "<span>"
            f'<span class="name">{_esc(profile.name)}</span>'
            f'<span class="tag">@{_esc(profile.login)}</span>'
            f"{detail}"
            "</span></a>"
        )
    return f'<div class="people">{"".join(cards)}</div>'


def _change_note(changes: tuple[FollowerChange, ...]) -> str:
    if not changes:
        return '<p class="when">No follow or unfollow has been recorded.</p>'
    items = "".join(
        f"<li>{_esc(change.login)} {_esc(change.change)}</li>"
        for change in changes
    )
    return f"<ul>{items}</ul>"


def _parts(parts: list[tuple[str, int, str]], *, aria: str) -> str:
    total = sum(count for _, count, _ in parts) or 1
    segments = []
    legend = []
    for label, count, color in parts:
        width = count / total * 100
        segments.append(f'<i style="width:{width:.2f}%;background:{color}"></i>')
        legend.append(
            f'<li><i class="swatch" style="--swatch:{color}"></i>{_esc(label)} {_num(count)}</li>'
        )
    return (
        f'<div class="stack" role="img" aria-label="{_esc(aria)}">{"".join(segments)}</div>'
        f'<ul class="legend">{"".join(legend)}</ul>'
    )


def _bars(
    series: list[tuple[str, int]],
    *,
    aria: str,
    label_ends: bool = False,
    peak: int | None = None,
) -> str:
    if not series:
        return ""
    width = 640
    height = 210
    pad_left = 36
    pad_right = 8
    pad_top = 18
    pad_bottom = 32
    inner_width = width - pad_left - pad_right
    inner_height = height - pad_top - pad_bottom
    highest = max(value for _, value in series) or 1
    count = len(series)
    gap = 3 if count <= 12 else 1
    bar_width = max((inner_width - gap * (count - 1)) / count, 1)
    shapes: list[str] = []
    labels: list[str] = []
    for index, (label, value) in enumerate(series):
        bar_height = 0 if value == 0 else max(value / highest * inner_height, 1)
        x = pad_left + index * (bar_width + gap)
        y = pad_top + inner_height - bar_height
        css = ' class="peak"' if peak is not None and value == peak and peak > 0 else ""
        shapes.append(
            f'<rect{css} x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}">'
            f"<title>{_esc(label)}: {_num(value)}</title></rect>"
        )
        if label_ends:
            show_label = index in {0, count // 2, count - 1}
        else:
            show_label = True
        if show_label:
            if label_ends and index == 0:
                anchor = "start"
                label_x = x
            elif label_ends and index == count - 1:
                anchor = "end"
                label_x = min(x + bar_width, width - pad_right)
            else:
                anchor = "middle"
                label_x = x + bar_width / 2
            labels.append(
                f'<text x="{label_x:.1f}" y="{height - 10}" text-anchor="{anchor}">{_esc(label)}</text>'
            )
    axis = (
        f'<line x1="{pad_left}" y1="{pad_top + inner_height}" x2="{width - pad_right}" y2="{pad_top + inner_height}"/>'
        f'<text x="4" y="{pad_top + 8}">{_num(highest)}</text>'
        f'<text x="4" y="{pad_top + inner_height}">{0}</text>'
    )
    return (
        f'<svg role="img" aria-label="{_esc(aria)}" viewBox="0 0 {width} {height}">'
        f"{axis}{''.join(shapes)}{''.join(labels)}</svg>"
    )


def _icon(name: str) -> str:
    paths = {
        "menu": "M2 4h12v1.5H2zm0 4.25h12v1.5H2zm0 4.25h12V14H2z",
        "contributions": "M2 2h5v5H2zm7 0h5v5H9zM2 9h5v5H2zm7 0h5v5H9z",
        "streak": "M8 1.5c.4 2.2-.6 3.4-1.6 4.5C5.2 7.3 4 8.6 4 10.5 4 13 5.8 14.5 8 14.5s4-1.5 4-4c0-2.4-1.5-3.6-2.4-4.6C8.8 4.8 8.2 3.6 8 1.5z",
        "commits": "M8 2a3 3 0 0 0-2.8 2H2v2h3.2A3 3 0 0 0 8 8a3 3 0 0 0 2.8-2H14V4h-3.2A3 3 0 0 0 8 2zm0 2a1 1 0 1 1 0 2 1 1 0 0 1 0-2zM5.2 10H2v2h3.2A3 3 0 0 0 8 14a3 3 0 0 0 2.8-2H14v-2h-3.2A3 3 0 0 0 8 8a3 3 0 0 0-2.8 2z",
        "repos": "M3 2h7l3 3v9H3zm7 1.2V6h2.8z",
        "prs": "M4 3a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm8 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5 7v4.2A3 3 0 0 0 7.8 14H10v-1.5H7.8A1.5 1.5 0 0 1 6.3 11V7zm6-1.2V9h1.5V5.8A3 3 0 0 0 9.2 3H8v1.5h1.2A1.5 1.5 0 0 1 11 5.8z",
        "issues": "M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zm0 2.2A1.1 1.1 0 1 1 8 6.4 1.1 1.1 0 0 1 8 4.2zM7.2 7.5h1.6V12H7.2z",
        "people": "M6 3.2A2.2 2.2 0 1 0 6 7.6 2.2 2.2 0 0 0 6 3.2zM2.4 13c0-2 1.6-3.4 3.6-3.4S9.6 11 9.6 13v.5H2.4zm8.1-8.6a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6zM10.2 9.8c1.5.3 2.6 1.5 2.6 3.2v.5h-2.4V13c0-.9-.3-1.7-.8-2.4.2-.3.4-.6.6-.8z",
        "orgs": "M2 14V5l6-3 6 3v9H9.5V9h-3v5zm2-2h1.5V9.5H4zm6.5 0H12V9.5h-1.5zM4 8h1.5V6.5H4zm6.5 0H12V6.5h-1.5z",
    }
    return f'<svg viewBox="0 0 16 16" aria-hidden="true"><path d="{paths[name]}"/></svg>'


def _swatch(color: str | None) -> str:
    if color and _COLOR.match(color):
        return color
    return "var(--accent)"


def _day(value: str) -> str:
    if "T" in value:
        return value.split("T", 1)[0]
    return value


def _days(value: int) -> str:
    unit = "day" if value == 1 else "days"
    return f"{_num(value)} {unit}"


def _num(value: int) -> str:
    return f"{value:,}"


def _esc(value: str) -> str:
    return html.escape(value, quote=True)
