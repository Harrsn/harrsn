#!/usr/bin/env python3
"""Render assets/bgp.svg — public repos as BGP peers, refreshed by Actions.

Peer state is derived from the last push:
    Established  pushed < 30 days ago
    Active       pushed < 180 days ago
    Idle         older

Env:
    GH_USER        GitHub login (default: Harrsn)
    GITHUB_TOKEN   optional; raises rate limit. Only public repos are listed either way.
    MAX_PEERS      rows to render (default: 8)

Stdlib only so the workflow needs no pip step.
"""
from __future__ import annotations

import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = os.environ.get("GH_USER", "Harrsn")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MAX_PEERS = int(os.environ.get("MAX_PEERS", "8"))
EXCLUDE = {USER.lower(), f"{USER.lower()}.github.io"}
OUT = Path(__file__).resolve().parent.parent / "assets" / "bgp.svg"

BG, BAR, FG, DIM = "#0d1117", "#161b22", "#c9d1d9", "#6e7681"
GREEN, CYAN, AMBER, RED = "#3fb950", "#58a6ff", "#d29922", "#f85149"

W, PAD_X, TOP, LH, FS = 860, 24, 58, 20, 14


def api(path: str):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"{USER}-profile-readme",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def fetch_repos() -> list[dict]:
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?type=owner&sort=pushed&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def updown(delta_s: float) -> str:
    """Cisco-style Up/Down: 00:42:10 under a day, 3d04h under a week, 5w2d beyond."""
    s = int(delta_s)
    d, rem = divmod(s, 86400)
    h, rem = divmod(rem, 3600)
    m, sec = divmod(rem, 60)
    if d == 0:
        return f"{h:02d}:{m:02d}:{sec:02d}"
    if d < 7:
        return f"{d}d{h:02d}h"
    if d < 365:
        return f"{d // 7}w{d % 7}d"
    return f"{d // 365}y{(d % 365) // 7}w"


def state(days: float) -> tuple[str, str]:
    if days < 30:
        return "Established", GREEN
    if days < 180:
        return "Active", AMBER
    return "Idle", RED


def t(x: float, y: float, s: str, fill: str = FG, anchor: str = "start") -> str:
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x}" y="{y}" fill="{fill}"{a}>{html.escape(s, quote=False)}</text>'


def build(repos: list[dict]) -> str:
    now = datetime.now(timezone.utc)
    peers = [
        r for r in repos
        if not r["fork"] and not r["archived"] and not r["private"] and r["name"].lower() not in EXCLUDE
    ][:MAX_PEERS]

    total_stars = sum(r["stargazers_count"] for r in repos if not r["fork"] and not r["private"])
    established = 0
    rows: list[str] = []
    y = TOP

    rows.append(t(PAD_X, y, "core-rtr01# ", CYAN) .replace("</text>", f'<tspan fill="{FG}">show bgp summary</tspan></text>'))
    y += LH
    rows.append(t(PAD_X, y, f"BGP router identifier 10.3.0.4, local AS number 65304", DIM))
    y += LH
    rows.append(t(PAD_X, y, f"{len(peers)} neighbors · {total_stars} prefixes (stars) received · refreshed {now:%Y-%m-%d %H:%M} UTC", DIM))
    y += LH + 8

    cols = [PAD_X, PAD_X + 230, PAD_X + 360, PAD_X + 430, PAD_X + 500, PAD_X + 600]
    for x, h in zip(cols, ["Neighbor", "Lang", "PfxRcd", "Forks", "Up/Down", "State"]):
        rows.append(t(x, y, h, DIM))
    y += 6
    rows.append(f'<line x1="{PAD_X}" x2="{W - PAD_X}" y1="{y}" y2="{y}" stroke="#30363d"/>')
    y += LH

    for r in peers:
        pushed = datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00"))
        age = (now - pushed).total_seconds()
        st, col = state(age / 86400)
        established += st == "Established"
        name = r["name"] if len(r["name"]) <= 26 else r["name"][:25] + "…"
        rows.append(
            f'<a href="{html.escape(r["html_url"])}" target="_blank">'
            + t(cols[0], y, name, FG) + "</a>"
        )
        rows.append(t(cols[1], y, (r["language"] or "—")[:14], CYAN))
        rows.append(t(cols[2], y, str(r["stargazers_count"]), FG))
        rows.append(t(cols[3], y, str(r["forks_count"]), FG))
        rows.append(t(cols[4], y, updown(age), DIM))
        rows.append(f'<circle cx="{cols[5] + 5}" cy="{y - 5}" r="4" fill="{col}"/>')
        rows.append(t(cols[5] + 16, y, st, col))
        y += LH

    if not peers:
        rows.append(t(PAD_X, y, "% No BGP neighbors configured", RED))
        y += LH

    y += 6
    rows.append(t(PAD_X, y, f"% {established}/{len(peers)} sessions Established in the last 30 days", GREEN if established else AMBER))
    height = y + 22

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-labelledby="t">
<title id="t">show bgp summary — {USER}'s public repositories and how recently each was pushed</title>
<style>text{{font:{FS}px ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace;white-space:pre}}</style>
<rect width="{W}" height="{height}" rx="10" fill="{BG}" stroke="#30363d"/>
<path d="M0 10a10 10 0 0 1 10-10h{W - 20}a10 10 0 0 1 10 10v22H0z" fill="{BAR}"/>
<circle cx="20" cy="16" r="6" fill="{RED}"/><circle cx="40" cy="16" r="6" fill="{AMBER}"/><circle cx="60" cy="16" r="6" fill="{GREEN}"/>
<text x="{W / 2}" y="21" text-anchor="middle" fill="{DIM}" style="font-size:12px">core-rtr01 — live · rebuilt daily by GitHub Actions</text>
{chr(10).join(rows)}
</svg>
"""


def main() -> int:
    try:
        repos = fetch_repos()
    except urllib.error.HTTPError as e:
        print(f"GitHub API error {e.code}: {e.read()[:300]!r}", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"network error: {e.reason}", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(repos), encoding="utf-8")
    print(f"wrote {OUT} ({len(repos)} repos scanned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
