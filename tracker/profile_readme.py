"""Markdown summary of the stored snapshots for the GitHub profile README."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tracker.dashboard import Dashboard, Profile, WorkItem

_SHOWN = 8
_PAGES = "https://{login}.github.io/commit-tracker/"


def render_profile_readme(dashboard: Dashboard) -> str:
    """Return the profile section built from the latest snapshots."""
    blocks = [
        "## GitHub activity",
        "",
        f"From the [commit tracker]({_PAGES.format(login=dashboard.login)}).",
        "",
        _summary(dashboard),
        _yearly(dashboard),
        _weekly(dashboard),
        _languages(dashboard),
        _repositories(
            "Repositories",
            None if dashboard.user_repositories is None else dashboard.user_repositories.repositories,
            f"https://github.com/{dashboard.login}?tab=repositories",
        ),
        _repositories(
            "Starred repositories",
            None if dashboard.starred is None else dashboard.starred.repositories,
            f"https://github.com/{dashboard.login}?tab=stars",
        ),
        _received_stars(dashboard),
        _work(
            "Pull requests",
            None if dashboard.pull_requests is None else dashboard.pull_requests.opened,
            None if dashboard.pull_requests is None else dashboard.pull_requests.items,
            _pull_request_counts(dashboard),
        ),
        _work(
            "Issues opened",
            None if dashboard.issues is None else dashboard.issues.opened,
            None if dashboard.issues is None else dashboard.issues.items,
            _issue_counts(dashboard),
        ),
        _people(dashboard),
    ]
    parts = [block.strip() for block in blocks if block and block.strip()]
    return "\n\n".join(parts) + "\n"


def write_profile_readme(login: str | None = None) -> str:
    """Render the profile markdown for the latest stored snapshots."""
    from tracker.dashboard import load_dashboard

    return render_profile_readme(load_dashboard(login))


def _summary(dashboard: Dashboard) -> str:
    rows: list[tuple[str, str]] = []
    total = dashboard.contributions_all_time
    if total is not None:
        rows.append(
            (
                "Contributions",
                f"{_num(total.total)}, {total.period_from} to {total.period_to}",
            )
        )
    last_year = dashboard.contributions_last_year
    if last_year is not None:
        rows.append(
            (
                "Last year",
                f"{_num(last_year.total)}, {last_year.period_from} to {last_year.period_to}",
            )
        )
    if dashboard.current_streak is not None:
        rows.append(("Current streak", _days(dashboard.current_streak.days)))
    if dashboard.longest_streak is not None:
        rows.append(("Longest streak", _days(dashboard.longest_streak.days)))
    if dashboard.commits_all_time is not None:
        rows.append(("Commits", _num(dashboard.commits_all_time.total)))
    if dashboard.commits_last_year is not None:
        rows.append(("Commits, last year", _num(dashboard.commits_last_year.total)))
    if dashboard.repositories is not None:
        repos = dashboard.repositories
        rows.append(
            (
                "Public repositories",
                f"{_num(repos.public_count)} ({_num(repos.source_count)} sources, {_num(repos.fork_count)} forks)",
            )
        )
    if dashboard.pull_requests is not None:
        rows.append(("Pull requests", f"{_num(dashboard.pull_requests.opened)} opened"))
    if dashboard.issues is not None:
        rows.append(("Issues", f"{_num(dashboard.issues.opened)} opened"))
    if dashboard.followers is not None:
        rows.append(("Followers", _num(dashboard.followers.count)))
    if dashboard.following is not None:
        following = dashboard.following
        rows.append(
            (
                "Following",
                f"{_num(following.following)} ({_num(following.user_count)} users, {_num(following.organization_count)} organizations)",
            )
        )
    if dashboard.organizations is not None:
        rows.append(("Organizations", _num(len(dashboard.organizations.organizations))))
    if dashboard.user_repositories is not None:
        rows.append(("Repositories", _num(len(dashboard.user_repositories.repositories))))
    if dashboard.starred is not None:
        rows.append(("Starred repositories", _num(len(dashboard.starred.repositories))))
    if dashboard.received_stars is not None:
        rows.append(("Stars received", _num(len(dashboard.received_stars.stars))))
    if not rows:
        return ""
    lines = ["| | |", "| --- | ---: |"]
    lines.extend(f"| {label} | {value} |" for label, value in rows)
    return "\n".join(lines) + "\n"


def _yearly(dashboard: Dashboard) -> str:
    yearly = dashboard.yearly
    if yearly is None or not yearly.years:
        return ""
    peak = max(year.contributions for year in yearly.years)
    lines = [
        "### Contributions per year",
        "",
        "| Year | Contributions |",
        "| --- | ---: |",
    ]
    for year in yearly.years:
        label = f"**{year.year}**" if year.contributions == peak and peak > 0 else str(year.year)
        count = f"**{_num(year.contributions)}**" if label.startswith("**") else _num(year.contributions)
        lines.append(f"| {label} | {count} |")
    return "\n".join(lines) + "\n"


def _weekly(dashboard: Dashboard) -> str:
    weekly = dashboard.weekly
    if weekly is None or not weekly.weeks:
        return ""
    peak = max(weekly.weeks, key=lambda week: week.commits)
    total = sum(week.commits for week in weekly.weeks)
    return (
        "### Commits per week\n\n"
        f"Sunday-start weeks. Highest week **{peak.week_start}**, "
        f"**{_num(peak.commits)}** commits. Total {_num(total)}.\n"
    )


def _languages(dashboard: Dashboard) -> str:
    languages = dashboard.languages
    if languages is None or not languages.languages:
        return ""
    lines = [
        "### Top languages",
        "",
        f"Share of bytes in {_num(languages.repository_count)} owned non-fork repositories.",
        "",
        "| Language | Share |",
        "| --- | ---: |",
    ]
    for language in languages.languages[:10]:
        lines.append(f"| {_md(language.name)} | {language.share:.1f}% |")
    return "\n".join(lines) + "\n"


def _pull_request_counts(dashboard: Dashboard) -> str:
    pull_requests = dashboard.pull_requests
    if pull_requests is None:
        return ""
    return (
        f"{_num(pull_requests.open_count)} open, "
        f"{_num(pull_requests.closed_count)} closed, "
        f"{_num(pull_requests.merged_count)} merged."
    )


def _issue_counts(dashboard: Dashboard) -> str:
    issues = dashboard.issues
    if issues is None:
        return ""
    return f"{_num(issues.open_count)} open, {_num(issues.closed_count)} closed."


def _work(
    title: str,
    opened: int | None,
    items: tuple[WorkItem, ...] | None,
    counts: str,
) -> str:
    if opened is None or items is None:
        return ""
    lines = [f"### {title}", "", f"{_num(opened)} opened. {counts}".rstrip(), ""]
    if items:
        recent = sorted(items, key=lambda item: item.updated_at, reverse=True)[:_SHOWN]
        active = sorted(items, key=lambda item: (item.comments, item.updated_at), reverse=True)[:_SHOWN]
        lines.extend(["Most recent:", ""])
        lines.extend(_work_lines(recent))
        lines.extend(["", "Most activity:", ""])
        lines.extend(_work_lines(active))
        lines.append("")
    return "\n".join(lines)


def _work_lines(items: list[WorkItem]) -> list[str]:
    lines = []
    for item in items:
        lines.append(
            f"- [{_md(item.title)}]({item.url}) · "
            f"{_md(item.repository)} #{item.number} · {_md(item.state)} · "
            f"{_num(item.comments)} comments · {_day(item.updated_at)}"
        )
    return lines


def _repositories(title: str, repositories: tuple | None, href: str) -> str:
    if repositories is None:
        return ""
    lines = [f"### [{title}]({href})", "", _num(len(repositories)), ""]
    if not repositories:
        lines.append("none")
        return "\n".join(lines) + "\n"
    for repository in repositories:
        meta = []
        if repository.language:
            meta.append(_md(repository.language))
        meta.append(f"{_num(repository.stars)} {'star' if repository.stars == 1 else 'stars'}")
        if repository.forks:
            meta.append(f"{_num(repository.forks)} forks")
        if repository.detail:
            meta.append(_md(repository.detail))
        description = f" — {_md(repository.description)}" if repository.description else ""
        lines.append(
            f"- [{_md(repository.name_with_owner)}]({repository.url}) · "
            f"{' · '.join(meta)}{description}"
        )
    return "\n".join(lines) + "\n"


def _received_stars(dashboard: Dashboard) -> str:
    if dashboard.received_stars is None:
        return ""
    stars = dashboard.received_stars.stars
    lines = ["### Starred by others", "", _num(len(stars)), ""]
    if not stars:
        lines.append("none")
        return "\n".join(lines) + "\n"
    lines.append(_cards(stars).rstrip())
    return "\n".join(lines) + "\n"


def _people(dashboard: Dashboard) -> str:
    blocks: list[str] = []
    login = dashboard.login
    if dashboard.followers is not None:
        blocks.append(
            "### [Followers](https://github.com/{login}?tab=followers)\n\n"
            "{count}\n\n{cards}{changes}".format(
                login=login,
                count=_num(dashboard.followers.count),
                cards=_cards(dashboard.followers.profiles),
                changes=_changes(dashboard),
            )
        )
    if dashboard.following is not None:
        following = dashboard.following
        blocks.append(
            "### [Following](https://github.com/{login}?tab=following)\n\n"
            "{count} · {users} users, {orgs} organizations\n\n"
            "**Users**\n\n{user_cards}\n"
            "**Organizations**\n\n{org_cards}".format(
                login=login,
                count=_num(following.following),
                users=_num(following.user_count),
                orgs=_num(following.organization_count),
                user_cards=_cards(following.users),
                org_cards=_cards(following.organizations),
            )
        )
    if dashboard.organizations is not None:
        blocks.append(
            "### Organizations\n\n"
            f"{_num(len(dashboard.organizations.organizations))} memberships\n\n"
            f"{_cards(dashboard.organizations.organizations)}"
        )
    return "\n".join(blocks)


def _cards(profiles: tuple[Profile, ...]) -> str:
    if not profiles:
        return "none\n"
    lines = []
    for profile in profiles:
        detail = f" · {_md(profile.detail)}" if profile.detail else ""
        lines.append(
            # f"- ![@{_md(profile.login)}]({profile.avatar_url}) "
            f"- [{_md(profile.name)}](https://github.com/{profile.login}) "
            f"`@{_md(profile.login)}`{detail}"
        )
    return "\n".join(lines) + "\n"


def _changes(dashboard: Dashboard) -> str:
    if not dashboard.follower_changes:
        return "\nNo follow or unfollow has been recorded.\n"
    lines = ["", ""]
    for change in dashboard.follower_changes:
        lines.append(f"- {_md(change.login)} {_md(change.change)}")
    lines.append("")
    return "\n".join(lines)


def _day(value: str) -> str:
    if "T" in value:
        return value.split("T", 1)[0]
    return value


def _days(value: int) -> str:
    unit = "day" if value == 1 else "days"
    return f"{_num(value)} {unit}"


def _num(value: int) -> str:
    return f"{value:,}"


def _md(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("|", "\\|")
        .replace("`", "'")
    )
