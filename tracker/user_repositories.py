"""Public repositories owned by a GitHub user, read with gh repo view."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from tracker.gh import graphql, repo_list, repo_view
from tracker.store import DB_PATH, save_user_repository_snapshot

_VIEWER_LOGIN_QUERY = """
query {
  viewer {
    login
  }
}
"""


@dataclass(frozen=True)
class UserRepository:
    name_with_owner: str
    name: str
    description: str
    url: str
    language: str
    stars: int
    forks: int
    is_fork: bool
    updated_at: str
    homepage_url: str


@dataclass(frozen=True)
class UserRepositoryReport:
    login: str
    repositories: tuple[UserRepository, ...]
    collected_at: str
    snapshot_path: str


def collect_user_repositories(login: str | None = None) -> UserRepositoryReport:
    """Store each public repository the user owns, using gh repo view."""
    resolved = login or graphql(_VIEWER_LOGIN_QUERY)["viewer"]["login"]
    listed = repo_list(resolved)
    repositories: list[UserRepository] = []
    for item in listed:
        if not isinstance(item, dict) or item.get("isPrivate"):
            continue
        name_with_owner = item.get("nameWithOwner") or ""
        if not name_with_owner:
            continue
        repositories.append(_from_view(repo_view(name_with_owner)))
    repositories.sort(key=lambda repository: repository.updated_at, reverse=True)

    collected_at = datetime.now(timezone.utc)
    report = UserRepositoryReport(
        login=resolved,
        repositories=tuple(repositories),
        collected_at=collected_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        snapshot_path=str(DB_PATH),
    )
    save_user_repository_snapshot(
        login=report.login,
        repositories=report.repositories,
        collected_at=report.collected_at,
    )
    return report


def format_report(report: UserRepositoryReport) -> str:
    lines = [
        f"login: {report.login}",
        f"repositories: {len(report.repositories)}",
    ]
    for repository in report.repositories:
        lines.append(
            f"{repository.name_with_owner}\t{repository.stars}\t{repository.language}"
        )
    lines.append(f"snapshot: {report.snapshot_path}")
    return "\n".join(lines)


def _from_view(payload: dict) -> UserRepository:
    language = payload.get("primaryLanguage") or {}
    language_name = language.get("name") if isinstance(language, dict) else ""
    url = payload.get("url") or ""
    homepage = payload.get("homepageUrl") or ""
    return UserRepository(
        name_with_owner=payload.get("nameWithOwner") or "",
        name=payload.get("name") or "",
        description=(payload.get("description") or "").strip(),
        url=url if url.startswith("https://") else "",
        language=language_name or "",
        stars=int(payload.get("stargazerCount") or 0),
        forks=int(payload.get("forkCount") or 0),
        is_fork=bool(payload.get("isFork")),
        updated_at=payload.get("updatedAt") or "",
        homepage_url=homepage if homepage.startswith("https://") else "",
    )
