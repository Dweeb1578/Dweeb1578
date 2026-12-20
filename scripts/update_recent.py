#!/usr/bin/env python3
"""Refresh the auto-updated Recently active on GitHub block in README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "Dweeb1578"
EXCLUDE = {
    "Dweeb1578",
    "internet-time-machine",
    "delhi-ev-tender-resilience",
}
MAX_REPOS = 5
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- recent-work:start -->"
END_MARKER = "<!-- recent-work:end -->"


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&sort=pushed&per_page=30"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_desc(text: str | None) -> str:
    if not text:
        return "Public repository"
    cleaned = text.replace("\u2014", " - ").replace("\u2013", " - ").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def fmt_date(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt.strftime("%Y-%m-%d")


def render_block(repos: list[dict]) -> str:
    picked = []
    for r in repos:
        if r.get("fork") or r.get("private") or r.get("archived"):
            continue
        name = r.get("name") or ""
        if name in EXCLUDE:
            continue
        picked.append(r)
        if len(picked) >= MAX_REPOS:
            break

    lines = [
        START_MARKER,
        "| Repository | What it does | Language | Last push |",
        "| --- | --- | --- | --- |",
    ]
    for r in picked:
        name = r["name"]
        url = r["html_url"]
        desc = clean_desc(r.get("description")).replace("|", "\\|")
        lang = r.get("language") or "Mixed"
        pushed = fmt_date(r.get("pushed_at"))
        stars = int(r.get("stargazers_count") or 0)
        star_suffix = f" ({stars} stars)" if stars >= 2 else ""
        lines.append(f"| [**{name}**]({url}){star_suffix} | {desc} | {lang} | {pushed} |")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines.append("")
    lines.append(f"<sub>Updated automatically via GitHub Actions on {today}.</sub>")
    lines.append(END_MARKER)
    return "\n".join(lines)


def main() -> None:
    readme = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in readme or END_MARKER not in readme:
        raise SystemExit("README.md is missing recent-work markers.")
    repos = fetch_repos()
    block = render_block(repos)
    pattern = re.compile(re.escape(START_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER))
    updated = pattern.sub(lambda _: block, readme, count=1)
    if updated != readme:
        README_PATH.write_text(updated, encoding="utf-8", newline="\n")
        print("Updated README.md recent-work section.")
    else:
        print("README.md already up to date.")


if __name__ == "__main__":
    main()
