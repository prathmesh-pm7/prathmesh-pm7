#!/usr/bin/env python3
"""Generate a lightweight SVG dashboard for the GitHub profile README."""

import json
import math
import os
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


def public_repositories():
    """Paginate so the dashboard stays complete as the profile grows."""
    result = []
    page = 1
    while True:
        batch = get_json(f"/users/{USERNAME}/repos?per_page=100&sort=updated&page={page}")
        result.extend(batch)
        if len(batch) < 100:
            return result
        page += 1


def event_label(event):
    kind = event.get("type", "Activity")
    repo = event.get("repo", {}).get("name", "").split("/")[-1]
    payload = event.get("payload", {})
    if kind == "PushEvent":
        count = payload.get("size")
        if not isinstance(count, int):
            commits = payload.get("commits")
            count = len(commits) if commits else None
        return f"Pushed {count} commit(s) to {repo}" if count is not None else f"Pushed to {repo}"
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


def text(x, y, value, size=16, color="#c9d1d9", weight="400", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-family="Segoe UI, Arial, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'
    )


def build_svg(user, repos, events, updated):
    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    languages = {}
    for repo in repos:
        language = repo.get("language")
        if language:
            languages[language] = languages.get(language, 0) + 1
    ranked = sorted(languages.items(), key=lambda item: (-item[1], item[0]))
    top_languages = ranked[:5]
    if len(ranked) > 5:
        top_languages.append(("Other", sum(count for _, count in ranked[5:])))
    total_languages = sum(languages.values())

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="570" viewBox="0 0 1000 570" role="img">',
        '<title>GitHub profile dashboard with repository statistics and language breakdown</title>',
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
        colors = ["#58a6ff", "#3fb950", "#d29922", "#bc8cff", "#f778ba", "#8b949e"]
        radius = 72
        circumference = 2 * math.pi * radius
        offset = 0
        parts.append(f'<circle cx="122" cy="356" r="{radius}" fill="none" stroke="#21262d" stroke-width="30"/>')
        for index, (language, count) in enumerate(top_languages):
            color = colors[index]
            length = circumference * count / total_languages
            parts.append(
                f'<circle cx="122" cy="356" r="{radius}" fill="none" stroke="{color}" '
                f'stroke-width="30" stroke-dasharray="{length:.3f} {max(0, circumference-length):.3f}" '
                f'stroke-dashoffset="{offset:.3f}" transform="rotate(-90 122 356)"/>'
            )
            offset -= length
            y = 278 + index * 31
            parts.extend([
                f'<rect x="224" y="{y-11}" width="11" height="11" rx="3" fill="{color}"/>',
                text(245, y, language[:24], 13, "#c9d1d9", "600"),
                text(489, y, f"{count} · {round(100*count/total_languages)}%", 12, "#8b949e", anchor="end"),
            ])
        parts.extend([
            text(122, 353, total_languages, 29, "#f0f6fc", "700", "middle"),
            text(122, 374, "language repos", 11, "#8b949e", anchor="middle"),
        ])
    else:
        parts.append(text(34, 280, "No public language data yet.", 13, "#8b949e"))

    recent = [event for event in events if event.get("type") != "PublicEvent"][:5]
    if recent:
        for index, event in enumerate(recent):
            y = 274 + index * 47
            label = event_label(event)
            if len(label) > 41:
                label = label[:38] + "..."
            created = event.get("created_at", "")
            date = created[:10] if created else ""
            parts.extend([
                f'<circle cx="544" cy="{y-5}" r="4" fill="#3fb950"/>',
                text(558, y, label, 13, "#c9d1d9"),
                text(966, y, date, 10, "#8b949e", anchor="end"),
            ])
    else:
        parts.append(text(535, 280, "No recent public events found.", 13, "#8b949e"))

    parts.extend([
        '<path d="M34 518 H966" stroke="#30363d"/>',
        text(34, 546, f"Updated {updated}", 11, "#8b949e"),
        text(966, 546, "github.com/" + USERNAME, 11, "#58a6ff", anchor="end"),
        "</svg>",
    ])
    return "\n".join(parts)


def main():
    user = get_json(f"/users/{USERNAME}")
    repos = public_repositories()
    events = get_json(f"/users/{USERNAME}/events/public?per_page=10")
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    svg = build_svg(user, repos, events, updated)
    os.makedirs("assets", exist_ok=True)
    with open("assets/profile-dashboard.svg", "w", encoding="utf-8") as output:
        output.write(svg)


if __name__ == "__main__":
    main()
