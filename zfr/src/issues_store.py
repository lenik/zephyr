# SPDX-License-Identifier: AGPL-3.0-or-later
"""SQLite store for ``zfr issues`` (project ``.config/zfr/issues.sqlite``)."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shape import resolve_layout

ISSUES_DB_REL = Path(".config") / "zfr" / "issues.sqlite"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'open',
    labels TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    closed_at TEXT,
    github_number INTEGER,
    github_repo TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER NOT NULL,
    body TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (issue_id) REFERENCES issues(id)
);
CREATE INDEX IF NOT EXISTS issues_state_idx ON issues(state);
CREATE INDEX IF NOT EXISTS comments_issue_idx ON comments(issue_id);
CREATE UNIQUE INDEX IF NOT EXISTS issues_github_idx
    ON issues(github_repo, github_number)
    WHERE github_number IS NOT NULL;
"""


class IssuesError(Exception):
    """User-facing failure reading or writing the issues database."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _author() -> str:
    return (
        os.environ.get("ZFR_ISSUE_AUTHOR")
        or os.environ.get("USER")
        or os.environ.get("LOGNAME")
        or ""
    )


def issues_db_path(start: Path | None = None) -> Path:
    """``issues.sqlite`` under the git/meta *repodir* (one DB per repository)."""
    layout = resolve_layout(start)
    root = layout.repodir if layout.repodir else layout.packagedir
    return root / ISSUES_DB_REL


def _split_labels(raw: str) -> list[str]:
    return [p.strip() for p in (raw or "").split(",") if p.strip()]


def _join_labels(labels: list[str] | None) -> str:
    seen: list[str] = []
    for item in labels or []:
        name = str(item).strip()
        if name and name not in seen:
            seen.append(name)
    return ",".join(seen)


def _migrate(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(issues)")}
    if "github_number" not in cols:
        conn.execute("ALTER TABLE issues ADD COLUMN github_number INTEGER")
    if "github_repo" not in cols:
        conn.execute("ALTER TABLE issues ADD COLUMN github_repo TEXT NOT NULL DEFAULT ''")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS issues_github_idx "
        "ON issues(github_repo, github_number) WHERE github_number IS NOT NULL"
    )
    conn.commit()


def _connect(path: Path, *, create: bool) -> sqlite3.Connection:
    if not create and not path.is_file():
        raise FileNotFoundError(path)
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if create or path.is_file():
        conn.executescript(_SCHEMA)
        _migrate(conn)
        conn.commit()
    return conn


def _row_issue(row: sqlite3.Row, *, comments: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    issue = {
        "number": int(row["id"]),
        "title": row["title"],
        "body": row["body"] or "",
        "state": (row["state"] or "open").lower(),
        "labels": _split_labels(row["labels"] or ""),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "closed_at": row["closed_at"],
        "github_number": row["github_number"],
        "github_repo": row["github_repo"] or "",
    }
    if issue["github_repo"] and issue["github_number"]:
        issue["url"] = (
            f"https://github.com/{issue['github_repo']}/issues/{issue['github_number']}"
        )
    if comments is not None:
        issue["comments"] = comments
    return issue


def _load_comments(conn: sqlite3.Connection, issue_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT author, body, created_at FROM comments WHERE issue_id = ? ORDER BY id",
        (issue_id,),
    ).fetchall()
    return [
        {
            "author": r["author"] or "",
            "body": r["body"] or "",
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def list_issues(
    db: Path,
    *,
    state: str = "open",
    limit: int = 30,
    labels: list[str] | None = None,
    search: str = "",
) -> list[dict[str, Any]]:
    if not db.is_file():
        return []
    conn = _connect(db, create=False)
    try:
        sql = "SELECT * FROM issues"
        args: list[Any] = []
        where: list[str] = []
        if state and state != "all":
            where.append("state = ?")
            args.append(state)
        if search:
            where.append("(title LIKE ? OR body LIKE ?)")
            like = f"%{search}%"
            args.extend([like, like])
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC"
        rows = conn.execute(sql, args).fetchall()
        want = [x.strip() for x in (labels or []) if x.strip()]
        out: list[dict[str, Any]] = []
        for row in rows:
            issue = _row_issue(row)
            if want and not all(lbl in issue["labels"] for lbl in want):
                continue
            out.append(issue)
            if limit and limit > 0 and len(out) >= int(limit):
                break
        return out
    finally:
        conn.close()


def _find_issue_row(conn: sqlite3.Connection, number: int) -> sqlite3.Row | None:
    row = conn.execute("SELECT * FROM issues WHERE id = ?", (number,)).fetchone()
    if row is not None:
        return row
    return conn.execute(
        "SELECT * FROM issues WHERE github_number = ? ORDER BY id LIMIT 1",
        (number,),
    ).fetchone()


def view_issue(db: Path, number: int) -> dict[str, Any]:
    if not db.is_file():
        raise IssuesError(f"issue {number} not found")
    conn = _connect(db, create=False)
    try:
        row = _find_issue_row(conn, number)
        if row is None:
            raise IssuesError(f"issue {number} not found")
        local_id = int(row["id"])
        return _row_issue(row, comments=_load_comments(conn, local_id))
    finally:
        conn.close()


def create_issue(
    db: Path,
    *,
    title: str,
    body: str,
    labels: list[str] | None = None,
    github_number: int | None = None,
    github_repo: str = "",
) -> dict[str, Any]:
    conn = _connect(db, create=True)
    try:
        now = _now()
        cur = conn.execute(
            "INSERT INTO issues (title, body, state, labels, created_at, updated_at, "
            "github_number, github_repo) VALUES (?, ?, 'open', ?, ?, ?, ?, ?)",
            (
                title,
                body or "",
                _join_labels(labels),
                now,
                now,
                github_number,
                github_repo or "",
            ),
        )
        conn.commit()
        number = int(cur.lastrowid)
    finally:
        conn.close()
    return view_issue(db, number)


def bind_github_issue(
    db: Path,
    number: int,
    *,
    github_number: int,
    github_repo: str,
) -> dict[str, Any]:
    issue = view_issue(db, number)
    conn = _connect(db, create=False)
    try:
        conn.execute(
            "UPDATE issues SET github_number = ?, github_repo = ?, updated_at = ? "
            "WHERE id = ?",
            (github_number, github_repo, _now(), issue["number"]),
        )
        conn.commit()
    finally:
        conn.close()
    return view_issue(db, issue["number"])


def close_issue(db: Path, number: int, *, comment: str = "") -> dict[str, Any]:
    if not db.is_file():
        raise IssuesError(f"issue {number} not found")
    conn = _connect(db, create=False)
    try:
        row = _find_issue_row(conn, number)
        if row is None:
            raise IssuesError(f"issue {number} not found")
        local_id = int(row["id"])
        now = _now()
        if comment.strip():
            conn.execute(
                "INSERT INTO comments (issue_id, body, author, created_at) VALUES (?, ?, ?, ?)",
                (local_id, comment.strip(), _author(), now),
            )
        conn.execute(
            "UPDATE issues SET state = 'closed', closed_at = ?, updated_at = ? WHERE id = ?",
            (now, now, local_id),
        )
        conn.commit()
    finally:
        conn.close()
    return view_issue(db, number)


def add_comment(db: Path, number: int, body: str) -> dict[str, Any]:
    if not body.strip():
        raise IssuesError("comment body required")
    if not db.is_file():
        raise IssuesError(f"issue {number} not found")
    conn = _connect(db, create=False)
    try:
        row = _find_issue_row(conn, number)
        if row is None:
            raise IssuesError(f"issue {number} not found")
        local_id = int(row["id"])
        now = _now()
        conn.execute(
            "INSERT INTO comments (issue_id, body, author, created_at) VALUES (?, ?, ?, ?)",
            (local_id, body.strip(), _author(), now),
        )
        conn.execute(
            "UPDATE issues SET updated_at = ? WHERE id = ?",
            (now, local_id),
        )
        conn.commit()
    finally:
        conn.close()
    return view_issue(db, number)


def open_issues(db: Path) -> list[dict[str, Any]]:
    return list_issues(db, state="open", limit=0)


def upsert_github_issue(
    db: Path,
    *,
    github_repo: str,
    github_number: int,
    title: str,
    body: str,
    state: str,
    labels: list[str] | None,
    created_at: str,
    updated_at: str,
    closed_at: str | None,
    comments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Insert or refresh a GitHub issue in the local SQLite store."""
    conn = _connect(db, create=True)
    try:
        row = conn.execute(
            "SELECT id FROM issues WHERE github_repo = ? AND github_number = ?",
            (github_repo, github_number),
        ).fetchone()
        now = updated_at or _now()
        closed = closed_at if (state or "").lower() == "closed" else None
        label_txt = _join_labels(labels)
        state_txt = (state or "open").lower()
        if row is None:
            cur = conn.execute(
                "INSERT INTO issues (title, body, state, labels, created_at, updated_at, "
                "closed_at, github_number, github_repo) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    title,
                    body or "",
                    state_txt,
                    label_txt,
                    created_at or now,
                    now,
                    closed,
                    github_number,
                    github_repo,
                ),
            )
            local_id = int(cur.lastrowid)
        else:
            local_id = int(row["id"])
            conn.execute(
                "UPDATE issues SET title = ?, body = ?, state = ?, labels = ?, "
                "updated_at = ?, closed_at = ? WHERE id = ?",
                (title, body or "", state_txt, label_txt, now, closed, local_id),
            )
        if comments is not None:
            existing = {
                (c["author"], c["created_at"], c["body"])
                for c in _load_comments(conn, local_id)
            }
            for item in comments:
                author = str(item.get("author") or "")
                created = str(item.get("created_at") or "")
                text = str(item.get("body") or "")
                key = (author, created, text)
                if key in existing or not text.strip():
                    continue
                conn.execute(
                    "INSERT INTO comments (issue_id, body, author, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (local_id, text, author, created or now),
                )
                existing.add(key)
        conn.commit()
    finally:
        conn.close()
    return view_issue(db, local_id)
