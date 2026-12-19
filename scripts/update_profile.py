#!/usr/bin/env python3
"""Generate a lightweight SVG dashboard for the GitHub profile README."""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "prathmesh-pm7")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "github-profile-dashboard",
    "X-GitHub-Api-Version": "2022-11-28",
}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def get_json(path):
    request = urllib.request.Request(API + path, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def event_label(event):
    kind = event.get("type", "Activity")
    repo = event.get("repo", {}).get("name", "").split("/")[-1]
    payload = event.get("payload", {})
    if kind == "PushEvent":
        count = len(payload.get("commits", []))
        return f"Pushed {count} commit(s) to {repo}"
    if kind == "CreateEvent":
        return f"Created {payload.get('ref_type', 'item')} in {repo}"
    if kind == "PullRequestEvent":
        action = payload.get("action", "updated")
        title = payload.get("pull_request", {}).get("title", "a pull request")
        return f"{action.title()} PR: {title}"
    if kind == "IssuesEvent":
        title = payload.get("issue", {}).get("title", "an issue")
        return f"{payload.get('action', 'updated').title()} issue: {title}"
    if kind == "WatchEvent":
        return f"Starred {repo}"
    if kind == "ForkEvent":
        return f"Forked {repo}"
    if kind == "ReleaseEvent":
        return f"Published a release in {repo}"
    return f"{kind.replace('Event', '')} activity in {repo}" if repo else "GitHub activity"


def text(x, y, value, size=16, color="#c9d1d9", weight="400"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'
    )


def main():
    user = get_json(f"/users/{USERNAME}")
    repos = get_json(f"/users/{USERNAME}/repos?per_page=100&sort=updated")
    events = get_json(f"/users/{USERNAME}/events/public?per_page=10")

    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    languages = {}
    for repo in repos:
        language = repo.get("language")
        if language:
            languages[language] = languages.get(language, 0) + 1
    top_languages = sorted(languages.items(), key=lambda item: item[1], reverse=True)[:5]
    max_language = max((count for _, count in top_languages), default=1)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="570" viewBox="0 0 1000 570">',
        '<rect width="1000" height="570" rx="22" fill="#0d1117"/>',
        '<rect x="1" y="1" width="998" height="568" rx="21" fill="none" stroke="#30363d"/>',
        text(34, 48, f"{USERNAME} / GitHub dashboard", 25, "#f0f6fc", "700"),
        text(34, 76, "A live snapshot, refreshed by GitHub Actions", 14, "#8b949e"),
    ]

    stats = [
        ("PUBLIC REPOS", user.get("public_repos", 0)),
        ("FOLLOWERS", user.get("followers", 0)),
        ("STARS EARNED", stars),
        ("FORKS", forks),
    ]
    for index, (label, value) in enumerate(stats):
        x = 34 + index * 238
        parts.extend([
            f'<rect x="{x}" y="102" width="218" height="92" rx="13" fill="#161b22" stroke="#30363d"/>',
            text(x + 16, 132, label, 11, "#8b949e", "600"),
            text(x + 16, 171, value, 29, "#58a6ff", "700"),
        ])

    parts.extend([
        text(34, 238, "LANGUAGE MIX", 15, "#f0f6fc", "700"),
        text(535, 238, "RECENT PUBLIC ACTIVITY", 15, "#f0f6fc", "700"),
    ])

    if top_languages:
        for index, (language, count) in enumerate(top_languages):
            y = 274 + index * 47
            bar_width = int(300 * count / max_language)
            parts.extend([
                text(34, y, language, 13, "#c9d1d9", "600"),
                f'<rect x="165" y="{y-13}" width="300" height="10" rx="5" fill="#21262d"/>',
                f'<rect x="165" y="{y-13}" width="{bar_width}" height="10" rx="5" fill="#3fb950"/>',
                text(480, y, count, 12, "#8b949e"),
            ])
    else:
        parts.append(text(34, 280, "No public language data yet.", 13, "#8b949e"))

    recent = [event for event in events if event.get("type") != "PublicEvent"][:5]
    if recent:
        for index, event in enumerate(recent):
            y = 274 + index * 47
            label = event_label(event)
            if len(label) > 52:
                label = label[:49] + "..."
            created = event.get("created_at", "")
            date = created[:10] if created else ""
            parts.extend([
                f'<circle cx="544" cy="{y-5}" r="4" fill="#3fb950"/>',
                text(558, y, label, 13, "#c9d1d9"),
                text(940, y, date, 10, "#8b949e"),
            ])
    else:
        parts.append(text(535, 280, "No recent public events found.", 13, "#8b949e"))

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts.extend([
        '<path d="M34 518 H966" stroke="#30363d"/>',
        text(34, 546, f"Updated {updated}", 11, "#8b949e"),
        text(966, 546, "github.com/" + USERNAME, 11, "#58a6ff"),
        "</svg>",
    ])

    os.makedirs("assets", exist_ok=True)
    with open("assets/profile-dashboard.svg", "w", encoding="utf-8") as output:
        output.write("\n".join(parts))


if __name__ == "__main__":
    main()
