"""Render the SVG panels used by the profile README.

Everything is drawn from live GitHub data (GraphQL API) in one terminal-style
visual language, so the README needs no third-party stats service.

    GITHUB_TOKEN=... python scripts/render_profile.py

Runs daily from .github/workflows/profile.yml. Standard library only.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

LOGIN = "akshinmrv"
OUT = Path(__file__).resolve().parent.parent / "assets"

# Featured repository first, then the grid. Empty GitHub descriptions fall back
# to these lines, written from each repository's own README.
FEATURED = "Voxa"
GRID = ["Lux-Demo", "Aura", "Rune", "NOCTURNE"]
FALLBACK_DESC = {
    "Rune": "Landing-page concept for an AI coding agent. React + Vite, hand-authored CSS, scroll-driven motion, Azerbaijani copy.",
    "NOCTURNE": "Landing-page concept for a night sleeper train. React + Vite, split-flap departure board, hand-written video fade engine.",
}

# ── palette ──────────────────────────────────────────────────────────────────
BG = "#0a0a0a"
PANEL = "#0d0d0d"
LINE = "#1e1e1e"
DIM = "#3a3a3a"
MUTED = "#7a7a7a"
TEXT = "#d4d4d4"
BRIGHT = "#f2f2f2"
ACCENT = "#39ff88"
HEAT = ["#151515", "#0d3a22", "#13663a", "#1fa35a", "#39ff88"]
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
CW = 0.6  # approximate monospace advance, in em


# ── data ─────────────────────────────────────────────────────────────────────
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        name description stargazerCount forkCount homepageUrl
        primaryLanguage { name }
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
  repository(owner: "akshinmrv", name: "Voxa") {
    latestRelease { tagName }
    releases { totalCount }
  }
}
"""


def fetch() -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-renderer"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]


# ── svg helpers ──────────────────────────────────────────────────────────────
def t(x, y, s, size=14, fill=TEXT, weight=400, anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}" {extra}>{escape(str(s))}</text>'
    )


def window(w, h, title, body, style=""):
    """A terminal window: hairline frame, monochrome traffic lights, path title."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>
text {{ font-family: {MONO}; }}
.blink {{ animation: blink 1.1s steps(1) infinite; }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
{style}
</style>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{BG}" stroke="{LINE}"/>
<path d="M1 38.5 H{w - 1}" stroke="{LINE}"/>
<circle cx="22" cy="19" r="5" fill="{DIM}"/><circle cx="40" cy="19" r="5" fill="{DIM}"/><circle cx="58" cy="19" r="5" fill="{DIM}"/>
{t(w / 2, 24, title, 12, MUTED, anchor="middle")}
{body}
</svg>
"""


def prompt(x, y, cmd, size=15):
    """`❯ cmd` with the chevron in the accent colour."""
    return t(x, y, "❯", size, ACCENT, 700) + t(x + size * 1.4, y, cmd, size, BRIGHT)


def fmt(n: int) -> str:
    return f"{n:,}"


def wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


# ── panels ───────────────────────────────────────────────────────────────────
def header() -> str:
    w, h = 1200, 400
    x = 56
    # Typed lines are revealed by a background-coloured cover sliding right in
    # character steps. With no animation support the cover simply sits off to
    # the side, so the text is always readable.
    typed = []
    style = []
    for i, (y, cmd, start) in enumerate([(98, "whoami", 0.3), (232, "cat ~/focus", 2.0), (338, "", 3.6)]):
        if not cmd:
            continue
        n = len(cmd)
        cw = 16 * CW
        cx = x + 16 * 1.4
        width = n * cw + 24
        typed.append(
            f'<rect class="cv{i}" x="{cx - 2:.1f}" y="{y - 18}" width="{width:.1f}" height="26" fill="{BG}"/>'
        )
        style.append(
            f".cv{i} {{ transform: translateX({width + 4:.1f}px); animation: cv{i} {n * 0.07:.2f}s steps({n}) {start}s both; }}"
            f"@keyframes cv{i} {{ from {{ transform: translateX(0); }} to {{ transform: translateX({width + 4:.1f}px); }} }}"
        )

    def fade(cls, delay):
        style.append(f".{cls} {{ animation: fade .5s ease-out {delay}s both; }}")
        return f'class="{cls}"'

    style.append("@keyframes fade { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }")

    tags = ["ai", "software", "security", "markets"]
    tag_svg, tx = [], x
    for tag in tags:
        tw = len(tag) * 15 * CW + 28
        tag_svg.append(
            f'<rect x="{tx}" y="252" width="{tw:.1f}" height="32" rx="4" fill="none" stroke="{DIM}"/>'
            + t(tx + 14, 273, tag, 15, TEXT)
        )
        tx += tw + 12

    # A real hexdump of a short signature, as a quiet texture on the right.
    sig = b"akshinmrv//baku 40.41N 49.87E /ai/sec/dev/mkt"
    hex_lines = []
    for row in range(0, len(sig), 8):
        chunk = sig[row : row + 8]
        hexes = " ".join(f"{b:02x}" for b in chunk).ljust(23)
        ascii_ = chunk.decode()
        hex_lines.append((f"{row:04x}", hexes, ascii_))
    hx, hy = 828, 104
    hex_svg = [f'<path d="M{hx - 36} 76 V 344" stroke="{LINE}"/>']
    for i, (off, hexes, ascii_) in enumerate(hex_lines):
        y = hy + i * 26
        hex_svg.append(t(hx, y, off, 12, DIM))
        hex_svg.append(t(hx + 48, y, hexes, 12, ACCENT if i == 0 else MUTED, extra='opacity="0.85"' if i == 0 else ""))
        hex_svg.append(t(hx + 238, y, ascii_, 12, DIM))
    hex_svg.append(t(hx, hy + len(hex_lines) * 26 + 18, "-- signature.bin --", 12, DIM))

    body = f"""
<defs><pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#ffffff" opacity="0.018"/></pattern></defs>
{prompt(x, 98, "whoami", 16)}
<g {fade("o1", 0.9)}>
{t(x, 158, "Akshin Miranov", 50, BRIGHT, 700, extra='letter-spacing="-1"')}
{t(x, 192, "founder & engineer @ servoogle  ·  baku, azerbaijan", 16, MUTED)}
</g>
{prompt(x, 232, "cat ~/focus", 16)}
<g {fade("o2", 2.9)}>{"".join(tag_svg)}</g>
<g {fade("o3", 3.4)}>{t(x, 338, "❯", 16, ACCENT, 700)}<rect class="blink" x="{x + 22}" y="323" width="10" height="19" fill="{ACCENT}"/></g>
{"".join(typed)}
<g {fade("o4", 0.4)}>{"".join(hex_svg)}</g>
<rect x="1" y="39" width="{w - 2}" height="{h - 40}" rx="10" fill="url(#scan)"/>
"""
    return window(w, h, "akshin@servoogle: ~", body, "\n".join(style))


def stats_panel(d: dict) -> str:
    w, h = 600, 300
    user = d["user"]
    cc = user["contributionsCollection"]
    days = [day for wk in cc["contributionCalendar"]["weeks"] for day in wk["contributionDays"]]
    cur, longest, run = 0, 0, 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        longest = max(longest, run)
    # Today may still be empty; a streak counts up to yesterday.
    tail = days[:-1] if days and not days[-1]["contributionCount"] else days
    for day in reversed(tail):
        if not day["contributionCount"]:
            break
        cur += 1
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])
    rows = [
        ("contributions", fmt(cc["contributionCalendar"]["totalContributions"]), "past 12 months"),
        ("commits", fmt(cc["totalCommitContributions"]), "past 12 months"),
        ("active days", fmt(sum(1 for x in days if x["contributionCount"])), f"of {len(days)}"),
        ("streak", f"{cur}d", f"longest {longest}d"),
        ("stars earned", fmt(stars), f"{user['repositories']['totalCount']} public repos"),
        ("voxa releases", fmt(d["repository"]["releases"]["totalCount"]), "shipped"),
    ]
    body = [prompt(28, 74, f"gh stats {LOGIN}", 16)]
    for i, (k, v, note) in enumerate(rows):
        y = 112 + i * 31
        body.append(t(28, y, k, 16, MUTED))
        body.append(f'<path d="M{28 + len(k) * 16 * CW + 10:.0f} {y - 5} H 318" stroke="{DIM}" stroke-dasharray="1 5"/>')
        body.append(t(352, y, v, 17, ACCENT if i == 0 else BRIGHT, 700, anchor="end"))
        body.append(t(370, y, note, 13, MUTED))
    return window(w, h, "~/stats", "\n".join(body))


def languages_panel(d: dict) -> str:
    w, h = 600, 300
    totals: dict[str, int] = {}
    for repo in d["user"]["repositories"]["nodes"]:
        if repo["name"].lower() == LOGIN:
            continue
        for e in repo["languages"]["edges"]:
            totals[e["node"]["name"]] = totals.get(e["node"]["name"], 0) + e["size"]
    grand = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])
    top = ranked[:5]
    rest = sum(v for _, v in ranked[5:])
    if rest:
        top.append(("other", rest))
    cells, cell, gap, bx = 22, 10, 3, 180
    body = [prompt(28, 74, "lang --by-bytes --public", 16)]
    for i, (name, size) in enumerate(top):
        y = 112 + i * 31
        pct = size / grand * 100
        filled = max(1, round(pct / 100 * cells)) if pct >= 0.5 else 0
        body.append(t(28, y, name.lower(), 16, TEXT if i < 2 else MUTED))
        for c in range(cells):
            on = c < filled
            fill = ACCENT if on else "#161616"
            op = (1.0 - i * 0.14) if on else 1
            body.append(f'<rect x="{bx + c * (cell + gap)}" y="{y - 13}" width="{cell}" height="15" rx="1.5" fill="{fill}" opacity="{op:.2f}"/>')
        body.append(t(572, y, f"{pct:.1f}%", 15, BRIGHT if i == 0 else MUTED, anchor="end"))
    return window(w, h, "~/languages", "\n".join(body))


def activity_panel(d: dict) -> str:
    w, h = 1200, 290
    cal = d["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    counts = [day["contributionCount"] for wk in weeks for day in wk["contributionDays"]]
    peak = max(counts) if counts else 0

    active = sorted(c for c in counts if c)
    cuts = [active[int(len(active) * q)] for q in (0.25, 0.5, 0.75)] if active else []

    def level(n):
        return 0 if n == 0 else 1 + sum(n > c for c in cuts)

    cs, gap = 15, 4
    gx, gy = 78, 104
    grid_w = len(weeks) * (cs + gap)
    gx = (w - grid_w) / 2 + 16
    out = [prompt(28, 74, "git log --since='1 year' --author=akshinmrv | heatmap")]
    month_seen = None
    for wi, wk in enumerate(weeks):
        for day in wk["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            di = (date.weekday() + 1) % 7  # Sunday first, as on GitHub
            x, y = gx + wi * (cs + gap), gy + di * (cs + gap)
            out.append(
                f'<rect x="{x:.0f}" y="{y}" width="{cs}" height="{cs}" rx="2.5" fill="{HEAT[level(day["contributionCount"])]}">'
                f'<title>{day["date"]}: {day["contributionCount"]}</title></rect>'
            )
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        if first.month != month_seen and first.day <= 7 and wi < len(weeks) - 2:
            out.append(t(gx + wi * (cs + gap), gy - 10, first.strftime("%b").lower(), 11, MUTED))
            month_seen = first.month
    for di, name in [(1, "mon"), (3, "wed"), (5, "fri")]:
        out.append(t(gx - 10, gy + di * (cs + gap) + 11, name, 11, DIM, anchor="end"))
    by = gy + 7 * (cs + gap) + 22
    out.append(t(gx, by, f"{fmt(cal['totalContributions'])} contributions  ·  peak {peak} in a day", 12, MUTED))
    lx = gx + grid_w - 5 * (cs + gap) - 4
    out.append(t(lx - 10, by, "less", 11, DIM, anchor="end"))
    for i, c in enumerate(HEAT):
        out.append(f'<rect x="{lx + i * (cs + gap)}" y="{by - 12}" width="{cs}" height="{cs}" rx="2.5" fill="{c}"/>')
    out.append(t(lx + 5 * (cs + gap) + 6, by, "more", 11, DIM))
    return window(w, h, "~/activity", "\n".join(out))


def featured_panel(d: dict, repo: dict) -> str:
    w, h = 1200, 290
    tag = (d["repository"]["latestRelease"] or {}).get("tagName", "")
    stages = ["video", "whisper", "translate", "tts / clone", "mix", "dubbed.mp4"]
    out = [t(32, 80, f"{LOGIN}/", 19, MUTED) + t(32 + len(LOGIN) * 19 * CW + 12, 80, repo["name"], 19, BRIGHT, 700)]
    out.append(t(1168, 80, f"★ {repo['stargazerCount']}  ·  {repo['forkCount']} forks  ·  {tag}  ·  MIT", 16, MUTED, anchor="end"))
    for i, line in enumerate(wrap(repo["description"], 104)[:2]):
        out.append(t(32, 120 + i * 27, line, 17, TEXT))
    # Pipeline: each stage a box, joined by arrows; the output box is lit.
    x, y = 32, 196
    for i, s in enumerate(stages):
        bw = len(s) * 16 * CW + 34
        last = i == len(stages) - 1
        out.append(f'<rect x="{x:.0f}" y="{y}" width="{bw:.0f}" height="40" rx="5" fill="{"#0d2a1a" if last else PANEL}" stroke="{ACCENT if last else DIM}"/>')
        out.append(t(x + bw / 2, y + 26, s, 16, ACCENT if last else TEXT, anchor="middle"))
        x += bw
        if not last:
            out.append(f'<path d="M{x + 7:.0f} {y + 20} H{x + 33:.0f}" stroke="{MUTED}"/><path d="M{x + 28:.0f} {y + 15} L{x + 34:.0f} {y + 20} L{x + 28:.0f} {y + 25}" fill="none" stroke="{MUTED}"/>')
            x += 40
    out.append(t(1168, y + 26, "pypi · ghcr · win installer", 14, MUTED, anchor="end"))
    return window(w, h, "~/projects/voxa  ·  featured", "\n".join(out))


def repo_panel(repo: dict) -> str:
    w, h = 600, 222
    desc = repo["description"] or FALLBACK_DESC.get(repo["name"], "")
    lang = (repo["primaryLanguage"] or {}).get("name", "")
    out = [t(28, 74, f"{LOGIN}/", 15, MUTED) + t(28 + len(LOGIN) * 15 * CW + 9, 74, repo["name"], 15, BRIGHT, 700)]
    for i, line in enumerate(wrap(desc, 54)[:3]):
        out.append(t(28, 108 + i * 23, line, 14, TEXT))
    out.append(f'<rect x="28" y="185" width="9" height="9" rx="1.5" fill="{ACCENT}"/>')
    out.append(t(45, 194, lang.lower(), 13, MUTED))
    parts = []
    if repo["homepageUrl"]:
        parts.append("live: " + repo["homepageUrl"].split("//", 1)[-1].rstrip("/"))
    if repo["stargazerCount"]:
        parts.append(f"★ {repo['stargazerCount']}")
    meta = "  ·  ".join(parts)
    out.append(t(572, 194, meta, 13, MUTED, anchor="end"))
    return window(w, h, f"~/projects/{repo['name'].lower()}", "\n".join(out))


def footer() -> str:
    w, h = 1200, 56
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="end of session">
<title>end of session</title>
<style>text {{ font-family: {MONO}; }} .blink {{ animation: blink 1.1s steps(1) infinite; }} @keyframes blink {{ 50% {{ opacity: 0; }} }} @media (prefers-reduced-motion: reduce) {{ .blink {{ animation: none; }} }}</style>
<path d="M0 28 H430" stroke="{LINE}"/><path d="M778 28 H1200" stroke="{LINE}"/>
{t(600, 33, "[ session open · baku 40.41°N 49.87°E ]", 13, MUTED, anchor="middle")}
<rect class="blink" x="760" y="20" width="7" height="15" fill="{ACCENT}"/>
</svg>
"""


def main() -> None:
    data = fetch()
    repos = {r["name"]: r for r in data["user"]["repositories"]["nodes"]}
    files = {
        "header.svg": header(),
        "stats.svg": stats_panel(data),
        "languages.svg": languages_panel(data),
        "activity.svg": activity_panel(data),
        "footer.svg": footer(),
        "voxa.svg": featured_panel(data, repos[FEATURED]),
    }
    for name in GRID:
        if name in repos:
            files[f"repo-{name.lower()}.svg"] = repo_panel(repos[name])
    OUT.mkdir(exist_ok=True)
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
    print(f"wrote {len(files)} panels to {OUT}")


if __name__ == "__main__":
    main()
