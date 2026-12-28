"""Pull requests and issues opened by a GitHub user."""

from __future__ import annotations

from dataclasses import dataclass

from tracker.gh import graphql

_PAGE = 100
_MAX_PAGES = 20


@dataclass(frozen=True)
class WorkItem:
    repository: str
    number: int
    title: str
    url: str
    state: str
    comments: int
    updated_at: str


def collect_work_items(login: str, kind: str) -> tuple[WorkItem, ...]:
    """Return every pull request or issue the user opened."""
    if kind not in {"pullRequests", "issues"}:
        raise ValueError(f"Unknown work item kind {kind}.")
    items: list[WorkItem] = []
    cursor: str | None = None
    query = _query(kind)
    for _ in range(_MAX_PAGES):
        variables = {"login": login}
        if cursor is not None:
            variables["after"] = cursor
        user = graphql(query, **variables)["user"]
        if user is None:
            raise RuntimeError(f"GitHub user {login} was not found.")
        connection = user[kind]
        for node in connection["nodes"]:
            item = _item(node)
            if item is not None:
                items.append(item)
        if not connection["pageInfo"]["hasNextPage"]:
            break
        cursor = connection["pageInfo"]["endCursor"]
    else:
        raise RuntimeError(f"{kind} scan stopped after {_MAX_PAGES * _PAGE} items.")
    return tuple(items)


def _query(kind: str) -> str:
    return f"""
query($login: String!, $after: String) {{
  user(login: $login) {{
    {kind}(first: {_PAGE}, after: $after) {{
      pageInfo {{
        hasNextPage
        endCursor
      }}
      nodes {{
        number
        title
        url
        state
        updatedAt
        comments {{
          totalCount
        }}
        repository {{
          nameWithOwner
        }}
      }}
    }}
  }}
}}
"""


def _item(node: dict | None) -> WorkItem | None:
    if not isinstance(node, dict) or not node.get("url"):
        return None
    repository = (node.get("repository") or {}).get("nameWithOwner") or ""
    comments = (node.get("comments") or {}).get("totalCount") or 0
    return WorkItem(
        repository=repository,
        number=int(node.get("number") or 0),
        title=node.get("title") or "",
        url=node["url"],
        state=(node.get("state") or "").lower(),
        comments=int(comments),
        updated_at=node.get("updatedAt") or "",
    )
