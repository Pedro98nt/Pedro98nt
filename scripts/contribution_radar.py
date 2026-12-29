"""Render the public GitHub contribution calendar as a PN Tecnologia network radar.
Uses only the calendar returned by GitHub, never synthetic contributions.
"""
import json
import sys
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

MONTHS = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
THEMES = {
    "dark": dict(bg="#0A1929", panel="#102237", border="#294B62", ink="#EEF8FF", muted="#91B0C4",
                 accent="#52DED0", scan="#78F4DB", cell=["#1C3043", "#164D51", "#217F7A", "#27B3A4", "#73F4BC"]),
    "light": dict(bg="#F4FAFC", panel="#FFFFFF", border="#B8D2DC", ink="#102C41", muted="#4C6E81",
                  accent="#087F80", scan="#20AFA1", cell=["#E5EEF2", "#B5DED4", "#6AC8B6", "#239F91", "#0A716F"]),
}

def render(cal, theme):
    c = THEMES[theme]
    weeks = cal["weeks"]
    entries = [d for w in weeks for d in w["contributionDays"]]
    if not entries or len(weeks) > 55:
        raise ValueError("Invalid or empty calendar returned by GitHub")
    days = sum(1 for d in entries if d["contributionCount"] > 0)
    total = sum(d["contributionCount"] for d in entries)
    if total != cal["totalContributions"]:
        raise ValueError("Contribution counts do not reconcile")
    gx, gy, pitch, cell = 82, 107, 14, 11
    gw = (len(weeks) - 1) * pitch + cell
    gh = 7 * pitch - 3
    speed = 9
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="276" viewBox="0 0 900 276" role="img" aria-labelledby="title desc">',
        '<title id="title">PN Tecnologia — Radar de contribuições</title>',
        f'<desc id="desc">Calendário público de Pedro98nt: {total} contribuições em {days} dias ativos. Varredura animada sobre dados reais do GitHub.</desc>',
        f'''<defs>
            <clipPath id="grid"><rect x="{gx-3}" y="{gy-2}" width="{gw+6}" height="{gh+4}" rx="3"/></clipPath>
            <linearGradient id="beam" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0" stop-color="{c["scan"]}" stop-opacity="0"/>
              <stop offset=".88" stop-color="{c["scan"]}" stop-opacity=".29"/>
              <stop offset="1" stop-color="{c["scan"]}" stop-opacity=".65"/>
            </linearGradient>
        </defs>''',
        f'''<style>
            text{{font-family:Arial,Helvetica,sans-serif}}
            .mono{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}}
            .scan{{animation:sweep {speed}s linear infinite}}
            .pulse{{opacity:0;animation:ping {speed}s ease-out infinite;animation-delay:var(--delay)}}
            .sweepicon{{transform-origin:41px 41px;animation:rotate 4s linear infinite}}
            .status{{animation:status 2.6s ease-in-out infinite}}
            @keyframes sweep{{0%{{transform:translateX(0)}}100%{{transform:translateX({gw+120}px)}}}}
            @keyframes ping{{0%{{opacity:.95;stroke-width:2}}6%{{opacity:.62}}14%,100%{{opacity:0;stroke-width:1}}}}
            @keyframes rotate{{to{{transform:rotate(360deg)}}}}
            @keyframes status{{0%,100%{{opacity:.5}}50%{{opacity:1}}}}
            @media(prefers-reduced-motion:reduce){{.scan,.pulse,.sweepicon,.status{{animation:none}}.scan,.pulse{{display:none}}.status{{opacity:1}}}}
        </style>''',
        f'<rect x="1" y="1" width="898" height="274" rx="15" fill="{c["bg"]}" stroke="{c["border"]}" stroke-width="2"/>',
        f'<rect x="14" y="14" width="872" height="54" rx="9" fill="{c["panel"]}" stroke="{c["border"]}"/>',
        f'<g fill="none" stroke="{c["accent"]}" stroke-width="1.3"><circle cx="41" cy="41" r="18"/><circle cx="41" cy="41" r="10" opacity=".5"/><path d="M23 41H59M41 23V59" opacity=".4"/></g>',
        f'<g class="sweepicon"><path d="M41 41 L41 23 A18 18 0 0 1 57 49 Z" fill="{c["accent"]}" opacity=".25"/><path d="M41 41L41 23" stroke="{c["scan"]}" stroke-width="2.5" stroke-linecap="round"/></g>',
        f'<circle cx="41" cy="41" r="3" fill="{c["accent"]}"/>',
        f'<text x="73" y="37" font-size="19" font-weight="700" fill="{c["ink"]}">PN TECNOLOGIA / RADAR DE CONTRIBUIÇÕES</text>',
        f'<text class="mono" x="74" y="54" font-size="11" letter-spacing=".9" fill="{c["muted"]}">GITHUB • TELEMETRIA DE ATIVIDADE</text>',
        f'<text x="875" y="38" text-anchor="end" font-size="24" font-weight="700" fill="{c["accent"]}">{total}</text>',
        f'<text x="874" y="54" text-anchor="end" font-size="10" letter-spacing=".8" fill="{c["muted"]}">CONTRIBUIÇÕES</text>',
        f'<rect x="14" y="77" width="872" height="135" rx="9" fill="{c["panel"]}" stroke="{c["border"]}"/>',
    ]
    for row, txt in enumerate(["DOM", "SEG", "TER", "QUA", "QUI", "SEX", "SÁB"]):
        out.append(f'<text class="mono" x="71" y="{gy+row*pitch+9}" text-anchor="end" font-size="9" fill="{c["muted"]}">{txt}</text>')
    last_month = None
    label_x = -100
    pulses = []
    for col, week in enumerate(weeks):
        x = gx + col*pitch
        data = week["contributionDays"]
        if not data:
            continue
        first = date.fromisoformat(data[0]["date"])
        if first.month != last_month:
            if x - label_x >= 31:
                out.append(f'<text class="mono" x="{x}" y="97" font-size="11" fill="{c["muted"]}">{MONTHS[first.month-1]}</text>')
                label_x = x
            last_month = first.month
        for day in data:
            dt = date.fromisoformat(day["date"])
            row = (dt.weekday()+1) % 7
            y = gy + row*pitch
            level = LEVELS[day["contributionLevel"]]
            count = day["contributionCount"]
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{c["cell"][level]}"><title>{dt.isoformat()} — {count} contribuições</title></rect>')
            if count > 0:
                delay = speed * (col*pitch) / (gw+120)
                pulses.append(f'<rect class="pulse" style="--delay:{delay:.3f}s" x="{x-1}" y="{y-1}" width="{cell+2}" height="{cell+2}" rx="3" fill="none" stroke="{c["scan"]}"/>')
    trail = gx-120
    out.append(f'<g clip-path="url(#grid)"><g class="scan"><rect x="{trail}" y="{gy-1}" width="120" height="{gh+2}" fill="url(#beam)"/><path d="M{gx} {gy-1}V{gy+gh+1}" stroke="{c["scan"]}" stroke-width="2" stroke-linecap="round"/></g>{"".join(pulses)}</g>')
    out.extend([
        f'<rect x="14" y="220" width="872" height="42" rx="9" fill="{c["panel"]}" stroke="{c["border"]}"/>',
        f'<circle class="status" cx="31" cy="241" r="4.5" fill="{c["accent"]}"/>',
        f'<text class="mono" x="44" y="245" font-size="11" font-weight="700" fill="{c["accent"]}">VARREDURA DO CALENDÁRIO</text>',
        f'<text x="265" y="245" font-size="12" fill="{c["muted"]}">{days} dias ativos • últimos 12 meses</text>',
        f'<text x="654" y="245" font-size="10" fill="{c["muted"]}">MENOS</text>',
    ])
    for i, color in enumerate(c["cell"]):
        out.append(f'<rect x="{704+i*17}" y="234" width="13" height="13" rx="2" fill="{color}"/>')
    out.append(f'<text x="796" y="245" font-size="10" fill="{c["muted"]}">MAIS</text>')
    out.append('</svg>')
    svg = "\n".join(out)
    ET.fromstring(svg)
    return svg

def main():
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (output / f"contribution-radar-{theme}.svg").write_text(render(calendar, theme), encoding="utf-8")
    print("Validated both SVGs from", len(calendar["weeks"]), "weeks;", calendar["totalContributions"], "contributions")
if __name__ == "__main__":
    main()
