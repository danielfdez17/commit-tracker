"""Stars that other people gave to the user's own public repositories."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from tracker.gh import get, graphql, repo_list
from tracker.profiles import account_profiles
from tracker.store import DB_PATH, save_received_star_snapshot

_VIEWER_LOGIN_QUERY = """
query {
  viewer {
    login
  }
}
"""


@dataclass(frozen=True)
class ReceivedStar:
    repository: str
    login: str
    name: str
    avatar_url: str


@dataclass(frozen=True)
class ReceivedStarReport:
    login: str
    stars: tuple[ReceivedStar, ...]
    collected_at: str
    snapshot_path: str


def collect_received_stars(login: str | None = None) -> ReceivedStarReport:
    """Store who starred each public repository owned by the user."""
    resolved = login or graphql(_VIEWER_LOGIN_QUERY)["viewer"]["login"]
    starred_repositories = [
        item["nameWithOwner"]
        for item in repo_list(resolved)
        if isinstance(item, dict)
        and not item.get("isPrivate")
        and int(item.get("stargazerCount") or 0) > 0
        and item.get("nameWithOwner")
    ]

    pending: list[tuple[str, str]] = []
    for repository in starred_repositories:
        payload = get(f"repos/{repository}/stargazers?per_page=100")
        if not isinstance(payload, list):
            raise RuntimeError(f"GitHub returned an unexpected stargazer list for {repository}.")
        for item in payload:
            if isinstance(item, dict) and item.get("login"):
                pending.append((repository, item["login"]))

    profiles = {
        profile.login.lower(): profile
        for profile in account_profiles(tuple(login for _, login in pending))
    }
    stars = tuple(
        ReceivedStar(
            repository=repository,
            login=stargazer,
            name=profiles[stargazer.lower()].name if stargazer.lower() in profiles else stargazer,
            avatar_url=(
                profiles[stargazer.lower()].avatar_url
                if stargazer.lower() in profiles
                else f"https://github.com/{stargazer}.png"
            ),
        )
        for repository, stargazer in pending
    )
    collected_at = datetime.now(timezone.utc)
    report = ReceivedStarReport(
        login=resolved,
        stars=stars,
        collected_at=collected_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        snapshot_path=str(DB_PATH),
    )
    save_received_star_snapshot(
        login=report.login,
        stars=report.stars,
        collected_at=report.collected_at,
    )
    return report


def format_report(report: ReceivedStarReport) -> str:
    lines = [
        f"login: {report.login}",
        f"stars: {len(report.stars)}",
    ]
    for star in report.stars:
        lines.append(f"{star.repository}\t{star.login}")
    lines.append(f"snapshot: {report.snapshot_path}")
    return "\n".join(lines)
