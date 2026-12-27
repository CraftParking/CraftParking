#!/usr/bin/env python3
"""Regenerate the SVG cards used by the profile README.

Reads public data from the GitHub API (no secrets needed; GITHUB_TOKEN is used
only to raise the rate limit) and writes light and dark variants of:

  assets/banner-*.svg   static header
  assets/stats-*.svg    ModbusLens numbers + downloads per release
  assets/langs-*.svg    language mix across my public, non-fork repositories

Run:  python scripts/update_stats.py
"""
import json
import os
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = "CraftParking"
FLAGSHIP = "ModbusLens"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

THEMES = {
    "light": dict(bg="#ffffff", card="#f6f8fa", border="#d0d7de", text="#1f2328", muted="#59636e",
                  accent="#0969da", accent2="#1a7f37", bar="#0969da", bar_dim="#b6d4fe"),
    "dark": dict(bg="#0d1117", card="#161b22", border="#30363d", text="#e6edf3", muted="#8b949e",
                 accent="#58a6ff", accent2="#3fb950", bar="#58a6ff", bar_dim="#1f3a5f"),
}
FONT = "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

LANG_COLORS = {
    "Python": "#3572A5", "Rust": "#dea584", "QML": "#44a51c", "C": "#555555", "C++": "#f34b7d",
    "JavaScript": "#f1e05a", "HTML": "#e34c26", "CSS": "#563d7c", "Shell": "#89e051",
    "Inno Setup": "#264b99", "TypeScript": "#3178c6", "Other": "#8b949e",
}


def api(path):
    req = urllib.request.Request("https://api.github.com" + path,
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-stats"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def collect():
    repo = api(f"/repos/{USER}/{FLAGSHIP}")
    releases = []
    page = 1
    while True:
        chunk = api(f"/repos/{USER}/{FLAGSHIP}/releases?per_page=100&page={page}")
        releases += chunk
        if len(chunk) < 100:
            break
        page += 1
    per_release = []
    for rel in sorted(releases, key=lambda r: r["published_at"] or ""):
        if rel.get("draft"):
            continue
        per_release.append((rel["tag_name"], sum(a["download_count"] for a in rel["assets"])))
    langs = {}
    for r in api(f"/users/{USER}/repos?per_page=100&type=owner"):
        if r["fork"] or r.get("archived"):
            continue
        for name, size in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[name] = langs.get(name, 0) + size
    return dict(stars=repo["stargazers_count"], forks=repo["forks_count"],
                downloads=sum(d for _, d in per_release), releases=per_release,
                license=(repo.get("license") or {}).get("spdx_id", ""), langs=langs)


def svg_open(w, h, t, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'font-family="{FONT}" role="img" {extra}>')


def banner(t):
    w, h = 1000, 210
    boxes = []
    words = ["0x01", "0x03", "0x00", "0x64", "0x00", "0x02", "0x85", "0xD4"]
    x = 520
    for i, word in enumerate(words):
        boxes.append(f'<rect x="{x}" y="118" width="54" height="34" rx="6" fill="{t["card"]}" '
                     f'stroke="{t["border"]}"/>'
                     f'<text x="{x + 27}" y="140" text-anchor="middle" font-family="{MONO}" font-size="13" '
                     f'fill="{t["accent"] if i in (1, 3) else t["muted"]}">{word}</text>')
        x += 58
    return "\n".join([
        svg_open(w, h, t, 'aria-label="Alvin - Automation Engineer"'),
        f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="none" stroke="{t["border"]}"/>',
        f'<rect x="40" y="52" width="6" height="86" rx="3" fill="{t["accent"]}"/>',
        f'<text x="62" y="96" font-size="52" font-weight="700" fill="{t["text"]}">Alvin</text>',
        f'<text x="62" y="128" font-size="19" fill="{t["muted"]}">Automation Engineer</text>',
        f'<text x="62" y="158" font-size="15" fill="{t["muted"]}">PLC · SCADA · IIoT  ·  Kerala, India</text>',
        f'<text x="520" y="100" font-family="{MONO}" font-size="12" fill="{t["muted"]}">'
        f'request: read 2 holding registers from unit 1, address 100</text>',
        *boxes,
        f'<text x="520" y="176" font-family="{MONO}" font-size="12" fill="{t["muted"]}">'
        f'unit · function · address · count · CRC</text>',
        '</svg>',
    ])


def fmt(n):
    return f"{n:,}"


def stats(t, d):
    w, h = 1000, 330
    tiles = [("Stars", fmt(d["stars"])), ("Forks", fmt(d["forks"])),
             ("Downloads", fmt(d["downloads"])), ("Releases", str(len(d["releases"])))]
    out = [svg_open(w, h, t, f'aria-label="{FLAGSHIP} in numbers"'),
           f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="none" stroke="{t["border"]}"/>',
           f'<text x="32" y="44" font-size="20" font-weight="700" fill="{t["text"]}">{FLAGSHIP} in numbers</text>',
           f'<text x="{w - 32}" y="44" text-anchor="end" font-size="13" fill="{t["muted"]}">'
           f'{escape(d["license"])} · updated {datetime.now(timezone.utc):%Y-%m-%d}</text>']
    tile_w = (w - 64 - 3 * 14) / 4
    for i, (label, value) in enumerate(tiles):
        x = 32 + i * (tile_w + 14)
        out += [f'<rect x="{x:.0f}" y="64" width="{tile_w:.0f}" height="78" rx="10" fill="{t["card"]}" '
                f'stroke="{t["border"]}"/>',
                f'<text x="{x + 18:.0f}" y="104" font-size="30" font-weight="700" fill="{t["accent"]}">{value}</text>',
                f'<text x="{x + 18:.0f}" y="128" font-size="13" fill="{t["muted"]}">{label}</text>']
    # downloads per release bar chart
    rel = d["releases"]
    top = max([n for _, n in rel] + [1])
    out.append(f'<text x="32" y="176" font-size="14" font-weight="600" fill="{t["text"]}">Downloads per release</text>')
    chart_x, chart_y, chart_w, chart_h = 32, 192, w - 64, 96
    n = max(len(rel), 1)
    slot = chart_w / n
    bar_w = min(slot * 0.55, 64)
    for i, (tag, count) in enumerate(rel):
        bx = chart_x + i * slot + (slot - bar_w) / 2
        bh = max(2, chart_h * count / top)
        last = i == len(rel) - 1
        out += [f'<rect x="{bx:.1f}" y="{chart_y + chart_h - bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" '
                f'fill="{t["bar"] if last else t["bar_dim"]}"/>',
                f'<text x="{bx + bar_w / 2:.1f}" y="{chart_y + chart_h - bh - 6:.1f}" text-anchor="middle" '
                f'font-size="12" font-weight="600" fill="{t["text"]}">{count}</text>',
                f'<text x="{bx + bar_w / 2:.1f}" y="{chart_y + chart_h + 18}" text-anchor="middle" '
                f'font-size="12" fill="{t["muted"]}">{escape(tag)}</text>']
    out.append('</svg>')
    return "\n".join(out)


def langs(t, d):
    items = sorted(d["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in items) or 1
    main = [(k, v) for k, v in items if v / total >= 0.01][:6]
    rest = total - sum(v for _, v in main)
    if rest > 0:
        main.append(("Other", rest))
    w, h = 1000, 150
    out = [svg_open(w, h, t, 'aria-label="Languages across my public repositories"'),
           f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
           f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="none" stroke="{t["border"]}"/>',
           f'<text x="32" y="40" font-size="16" font-weight="700" fill="{t["text"]}">Languages</text>',
           f'<text x="{w - 32}" y="40" text-anchor="end" font-size="13" fill="{t["muted"]}">'
           f'public repositories, by code size</text>']
    bar_x, bar_w, bar_y = 32, w - 64, 56
    out.append(f'<clipPath id="r"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="12" rx="6"/></clipPath>')
    x = bar_x
    out.append('<g clip-path="url(#r)">')
    for name, size in main:
        seg = bar_w * size / total
        out.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{seg + 0.5:.1f}" height="12" '
                   f'fill="{LANG_COLORS.get(name, "#8b949e")}"/>')
        x += seg
    out.append('</g>')
    col_w = (w - 64) / max(len(main), 1)
    for i, (name, size) in enumerate(main):
        cx = bar_x + i * col_w
        out += [f'<circle cx="{cx + 6:.0f}" cy="102" r="6" fill="{LANG_COLORS.get(name, "#8b949e")}"/>',
                f'<text x="{cx + 18:.0f}" y="107" font-size="14" font-weight="600" fill="{t["text"]}">{escape(name)}</text>',
                f'<text x="{cx + 18:.0f}" y="127" font-size="13" fill="{t["muted"]}">{100 * size / total:.1f}%</text>']
    out.append('</svg>')
    return "\n".join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    data = collect()
    for name, t in THEMES.items():
        for stem, builder in (("banner", lambda th: banner(th)), ("stats", lambda th: stats(th, data)),
                              ("langs", lambda th: langs(th, data))):
            with open(os.path.join(OUT, f"{stem}-{name}.svg"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(builder(t) + "\n")
    print("stars", data["stars"], "downloads", data["downloads"], "releases", len(data["releases"]))


if __name__ == "__main__":
    main()
