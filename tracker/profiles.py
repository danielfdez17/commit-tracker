"""Display names and avatars for GitHub accounts."""

from __future__ import annotations

from dataclasses import dataclass

from tracker.gh import graphql

_BATCH = 20


@dataclass(frozen=True)
class AccountProfile:
    login: str
    name: str
    avatar_url: str


def account_profiles(logins: tuple[str, ...] | list[str]) -> tuple[AccountProfile, ...]:
    """Look up the display name and avatar for each login."""
    unique: list[str] = []
    seen: set[str] = set()
    for login in logins:
        key = login.lower()
        if not login or key in seen:
            continue
        seen.add(key)
        unique.append(login)

    found: dict[str, AccountProfile] = {}
    for start in range(0, len(unique), _BATCH):
        chunk = unique[start : start + _BATCH]
        found.update(_lookup(chunk))

    return tuple(
        found.get(login) or AccountProfile(login=login, name=login, avatar_url=_fallback_avatar(login))
        for login in unique
    )


def _lookup(logins: list[str]) -> dict[str, AccountProfile]:
    fields = []
    for index, login in enumerate(logins):
        fields.append(
            f'a{index}: repositoryOwner(login: "{_escape(login)}") {{'
            " login avatarUrl"
            " ... on User { name }"
            " ... on Organization { name }"
            " }"
        )
    data = graphql("query {\n" + "\n".join(fields) + "\n}")
    profiles: dict[str, AccountProfile] = {}
    for index, login in enumerate(logins):
        node = data.get(f"a{index}")
        if not isinstance(node, dict) or not node.get("login"):
            continue
        name = (node.get("name") or "").strip() or node["login"]
        avatar = node.get("avatarUrl") or _fallback_avatar(node["login"])
        profiles[login] = AccountProfile(login=node["login"], name=name, avatar_url=avatar)
        profiles[node["login"]] = profiles[login]
    return profiles


def _escape(login: str) -> str:
    return login.replace("\\", "\\\\").replace('"', '\\"')


def _fallback_avatar(login: str) -> str:
    return f"https://github.com/{login}.png"
