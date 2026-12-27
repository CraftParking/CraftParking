#!/usr/bin/env python3
"""Regenerate the SVG cards used by the profile README.

Reads public data from the GitHub API (no secrets needed; GITHUB_TOKEN is used
only to raise the rate limit) and writes:

  assets/banner.svg          header (same in light and dark)
  assets/overview-*.svg      a few headline numbers
  assets/projects-*.svg      one card per public, non-fork project
  assets/langs-*.svg         language mix across those projects

Run:  python scripts/update_stats.py
"""
import json
import os
import textwrap
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = "CraftParking"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
EXCLUDE = {USER, "IFB-App-Releases"}          # the profile repo itself and a releases-only repo
FALLBACK_DESCRIPTION = {                       # used when a repo has no description of its own
    "IEC2ESP": "Compiler backbone that turns IEC 61131-3 (Structured Text and Ladder) into C for ESP32.",
    "Basic-terminal-emulator": "A small terminal emulator in Python and PyQt6 with ANSI, 256-colour and RGB support.",
    "codegen-evolution": "A genetic-programming sandbox that evolves small expression trees against a fitness function.",
}

THEMES = {
    "light": dict(bg="#ffffff", card="#f6f8fa", border="#d0d7de", text="#1f2328", muted="#59636e"),
    "dark": dict(bg="#0d1117", card="#161b22", border="#30363d", text="#e6edf3", muted="#8b949e"),
}
TILE_COLORS = ["#8250df", "#0969da", "#1a7f37", "#e16f24"]
FONT = "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
LANG_COLORS = {
    "Python": "#3572A5", "Rust": "#dea584", "QML": "#44a51c", "C": "#9aa0a6", "C++": "#f34b7d",
    "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#8e5bd4", "Shell": "#89e051",
    "Inno Setup": "#264b99", "C#": "#178600", "PowerShell": "#012456", "Kotlin": "#A97BFF", "Swift": "#F05138", "TypeScript": "#3178c6", "Other": "#8b949e",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def collect():
    user = api(f"/users/{USER}")
    repos = []
    for r in api(f"/users/{USER}/repos?per_page=100&type=owner"):
        if r["fork"] or r.get("archived") or r["name"] in EXCLUDE:
            continue
        langs = api(f"/repos/{USER}/{r['name']}/languages")
        repos.append(dict(name=r["name"], description=(r["description"] or FALLBACK_DESCRIPTION.get(r["name"], "")).strip().strip("\"'").strip(),
                          stars=r["stargazers_count"], forks=r["forks_count"], language=r["language"] or "",
                          pushed=r["pushed_at"], langs=langs))
    repos.sort(key=lambda r: (-r["stars"], r["pushed"]), reverse=False)
    langs = {}
    for r in repos:
        for name, size in r["langs"].items():
            langs[name] = langs.get(name, 0) + size
    extra = {}
    path = os.path.join(os.path.dirname(OUT), "data", "private-totals.json")   # aggregate numbers only, no names
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            extra = json.load(fh)
    for name, size in extra.get("languages", {}).items():
        langs[name] = langs.get(name, 0) + size
    return dict(user=user, repos=repos, langs=langs,
                stars=sum(r["stars"] for r in repos) + extra.get("stars", 0),
                total_projects=len(repos) + extra.get("projects", 0), since=user["created_at"][:4])


def head(w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}" role="img" aria-label="{escape(label)}">')


def frame(w, h, t):
    return [f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="none" stroke="{t["border"]}"/>']


def banner():
    w, h = 1000, 230
    wave = "M520 150 h30 v-34 h60 v34 h40 v-34 h30 v34 h70 v-34 h50 v34 h60 v-34 h40 v34 h60"
    sine = "M520 188 " + " ".join(
        f"Q{520 + i * 60 + 15} {188 - 22 if i % 2 == 0 else 188 + 22} {520 + i * 60 + 30} 188 T{520 + i * 60 + 60} 188"
        for i in range(0, 7, 2))
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" opacity="{o}"/>'
                   for x, y, r, o in [(120, 40, 3, .5), (310, 28, 2, .4), (430, 60, 4, .35), (880, 36, 3, .5),
                                      (940, 80, 2, .4), (700, 34, 2, .5), (60, 190, 3, .35), (460, 200, 2, .4)])
    return "\n".join([
        head(w, h, "Alvin - Automation Engineer"),
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#6e40c9"/><stop offset="0.55" stop-color="#1f6feb"/>'
        '<stop offset="1" stop-color="#14b8a6"/></linearGradient></defs>',
        f'<rect width="{w}" height="{h}" rx="16" fill="url(#g)"/>',
        dots,
        f'<text x="52" y="108" font-size="60" font-weight="800" fill="#ffffff">Alvin</text>',
        f'<text x="54" y="146" font-size="22" fill="#ffffff" opacity="0.95">Automation Engineer</text>',
        f'<text x="54" y="180" font-size="16" fill="#ffffff" opacity="0.85">PLC  ·  SCADA  ·  IIoT  ·  Kerala, India</text>',
        f'<path d="{wave}" fill="none" stroke="#ffffff" stroke-width="3" stroke-linejoin="round" opacity="0.9"/>',
        f'<path d="{sine}" fill="none" stroke="#fde68a" stroke-width="3" stroke-linecap="round" opacity="0.95"/>',
        f'<text x="520" y="86" font-size="13" fill="#ffffff" opacity="0.8" font-family="ui-monospace, Consolas, monospace">'
        f'build  ·  test  ·  automate</text>',
        '</svg>'])


def overview(t, d):
    w, h = 1000, 130
    since = d["since"]
    tiles = [("Projects", str(d["total_projects"])), ("Stars earned", str(d["stars"])),
             ("Languages", str(len([k for k in d["langs"] if k not in ('Inno Setup',)]))),
             ("On GitHub since", since)]
    out = [head(w, h, "Overview")] + frame(w, h, t)
    tile_w = (w - 64 - 3 * 14) / 4
    for i, (label, value) in enumerate(tiles):
        x = 32 + i * (tile_w + 14)
        c = TILE_COLORS[i]
        out += [f'<rect x="{x:.0f}" y="24" width="{tile_w:.0f}" height="82" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>',
                f'<rect x="{x:.0f}" y="24" width="6" height="82" rx="3" fill="{c}"/>',
                f'<text x="{x + 24:.0f}" y="66" font-size="34" font-weight="800" fill="{c}">{value}</text>',
                f'<text x="{x + 24:.0f}" y="91" font-size="14" fill="{t["muted"]}">{label}</text>']
    out.append('</svg>')
    return "\n".join(out)


def projects(t, d):
    repos = d["repos"]
    cols, gap, card_h = 2, 16, 122
    card_w = (1000 - 64 - gap) // cols
    rows = (len(repos) + cols - 1) // cols
    w, h = 1000, 32 + rows * (card_h + gap) - gap + 32
    out = [head(w, h, "Projects")] + frame(w, h, t)
    for i, r in enumerate(repos):
        x = 32 + (i % cols) * (card_w + gap)
        y = 32 + (i // cols) * (card_h + gap)
        color = LANG_COLORS.get(r["language"], "#8b949e")
        out += [f'<rect x="{x}" y="{y}" width="{card_w}" height="{card_h}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>',
                f'<rect x="{x}" y="{y}" width="6" height="{card_h}" rx="3" fill="{color}"/>',
                f'<text x="{x + 24}" y="{y + 32}" font-size="18" font-weight="700" fill="{t["text"]}">{escape(r["name"])}</text>']
        lines = textwrap.wrap(r["description"], 54)[:2] or [""]
        if len(textwrap.wrap(r["description"], 54)) > 2:
            lines[1] = lines[1][:55].rstrip() + "..."
        for j, line in enumerate(lines):
            out.append(f'<text x="{x + 24}" y="{y + 60 + j * 20}" font-size="14" fill="{t["muted"]}">{escape(line)}</text>')
        fy = y + card_h - 14
        if r["language"]:
            out += [f'<circle cx="{x + 30}" cy="{fy - 4}" r="6" fill="{color}"/>',
                    f'<text x="{x + 44}" y="{fy}" font-size="13" fill="{t["muted"]}">{escape(r["language"])}</text>']
        if r["stars"]:
            out.append(f'<text x="{x + card_w - 20}" y="{fy}" text-anchor="end" font-size="13" '
                       f'fill="#e3b341">★ {r["stars"]}</text>')
    out.append('</svg>')
    return "\n".join(out)


def langs(t, d):
    items = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in items) or 1
    main = [(k, v) for k, v in items if v / total >= 0.002][:7]
    rest = total - sum(v for _, v in main)
    if rest > 0:
        main.append(("Other", rest))
    w, h = 1000, 150
    out = [head(w, h, "Languages")] + frame(w, h, t)
    out += [f'<text x="32" y="40" font-size="16" font-weight="700" fill="{t["text"]}">Languages</text>',
            f'<text x="{w - 32}" y="40" text-anchor="end" font-size="13" fill="{t["muted"]}">across all my projects, by code size</text>']
    bar_x, bar_w, bar_y = 32, w - 64, 56
    out.append(f'<clipPath id="r"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="14" rx="7"/></clipPath><g clip-path="url(#r)">')
    x = bar_x
    for name, size in main:
        seg = bar_w * size / total
        out.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{seg + 0.5:.1f}" height="14" fill="{LANG_COLORS.get(name, "#8b949e")}"/>')
        x += seg
    out.append('</g>')
    col_w = (w - 64) / max(len(main), 1)
    for i, (name, size) in enumerate(main):
        cx = bar_x + i * col_w
        out += [f'<circle cx="{cx + 6:.0f}" cy="104" r="6" fill="{LANG_COLORS.get(name, "#8b949e")}"/>',
                f'<text x="{cx + 18:.0f}" y="109" font-size="14" font-weight="600" fill="{t["text"]}">{escape(name)}</text>',
                f'<text x="{cx + 18:.0f}" y="129" font-size="13" fill="{t["muted"]}">{100 * size / total:.1f}%</text>']
    out.append('</svg>')
    return "\n".join(out)


def write(name, text):
    """Write assets/<stem>.<hash>.svg and point README.md at it.

    GitHub serves README images through a cache keyed by URL, so a changed card
    under an unchanged file name can stay stale for a long time. A hash in the
    file name makes every change a new URL."""
    import glob
    import hashlib
    import re
    stem = name[:-4]
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    new = f"{stem}.{digest}.svg"
    for old in glob.glob(os.path.join(OUT, f"{stem}.*.svg")) + glob.glob(os.path.join(OUT, name)):
        if os.path.basename(old) != new:
            os.remove(old)
    with open(os.path.join(OUT, new), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")
    readme = os.path.join(os.path.dirname(OUT), "README.md")
    with open(readme, encoding="utf-8", newline="") as fh:
        body = fh.read()
    updated = re.sub(rf"assets/{re.escape(stem)}(\.[0-9a-f]{{8}})?\.svg", f"assets/{new}", body)
    if updated != body:
        with open(readme, "w", encoding="utf-8", newline="") as fh:
            fh.write(updated)


def main():
    os.makedirs(OUT, exist_ok=True)
    data = collect()
    write("banner.svg", banner())
    for name, t in THEMES.items():
        write(f"overview-{name}.svg", overview(t, data))
        write(f"projects-{name}.svg", projects(t, data))
        write(f"langs-{name}.svg", langs(t, data))
    print("projects", [r["name"] for r in data["repos"]], "stars", data["stars"],
          "updated", datetime.now(timezone.utc).strftime("%Y-%m-%d"))


if __name__ == "__main__":
    main()
