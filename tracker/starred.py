"""Repositories starred by a GitHub user."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from tracker.gh import get, graphql
from tracker.store import DB_PATH, save_starred_snapshot

_VIEWER_LOGIN_QUERY = """
query {
  viewer {
    login
  }
}
"""


@dataclass(frozen=True)
class StarredRepository:
    name_with_owner: str
    description: str
    url: str
    language: str
    stars: int


@dataclass(frozen=True)
class StarredReport:
    login: str
    repositories: tuple[StarredRepository, ...]
    collected_at: str
    snapshot_path: str


def collect_starred(login: str | None = None) -> StarredReport:
    """Store the public repositories starred by the user."""
    resolved = login or graphql(_VIEWER_LOGIN_QUERY)["viewer"]["login"]
    profile = get(f"users/{resolved}")
    if not isinstance(profile, dict) or not profile.get("login"):
        raise RuntimeError(f"GitHub user {resolved} was not found.")
    canonical = profile["login"]
    payload = get(f"users/{canonical}/starred?per_page=100")
    if not isinstance(payload, list):
        raise RuntimeError("GitHub returned an unexpected starred repository list.")

    repositories = tuple(
        repository
        for repository in (_starred(item) for item in payload)
        if repository is not None
    )
    collected_at = datetime.now(timezone.utc)
    report = StarredReport(
        login=canonical,
        repositories=repositories,
        collected_at=collected_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        snapshot_path=str(DB_PATH),
    )
    save_starred_snapshot(
        login=report.login,
        repositories=report.repositories,
        collected_at=report.collected_at,
    )
    return report


def format_report(report: StarredReport) -> str:
    lines = [
        f"login: {report.login}",
        f"starred: {len(report.repositories)}",
    ]
    for repository in report.repositories:
        lines.append(f"{repository.name_with_owner}\t{repository.stars}")
    lines.append(f"snapshot: {report.snapshot_path}")
    return "\n".join(lines)


def _starred(item: object) -> StarredRepository | None:
    if not isinstance(item, dict) or item.get("private"):
        return None
    name = item.get("full_name") or ""
    url = item.get("html_url") or ""
    if not name or not url.startswith("https://"):
        return None
    return StarredRepository(
        name_with_owner=name,
        description=(item.get("description") or "").strip(),
        url=url,
        language=item.get("language") or "",
        stars=int(item.get("stargazers_count") or 0),
    )
