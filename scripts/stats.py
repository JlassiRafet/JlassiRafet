"""Writes assets/status.svg from public GitHub data. Needs `gh` and GH_TOKEN."""
import json, subprocess, calendar, pathlib
from datetime import date, datetime, timezone
from html import escape

U = "JlassiRafet"
# Monaspace Neon Regular, ASCII subset, base64 woff2. (c) 2023 GitHub, SIL OFL 1.1 (scripts/MONASPACE-OFL.txt)
FONT = pathlib.Path(__file__).with_name("monaspace-neon-subset.b64").read_text().strip()
Q = '''{user(login:"%s"){createdAt followers{totalCount}
 contributionsCollection{totalCommitContributions}
 repositories(privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}''' % U


def add_months(a, n):
    y, mo = a.year + (a.month - 1 + n) // 12, (a.month - 1 + n) % 12 + 1
    return date(y, mo, min(a.day, calendar.monthrange(y, mo)[1]))


def age(a, b):
    n = (b.year - a.year) * 12 + b.month - a.month
    if add_months(a, n) > b:
        n -= 1
    return n // 12, n % 12, (b - add_months(a, n)).days


def svg(u, today):
    created = datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00")).date()
    y, m, d = age(created, today)
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:5]
    rows = [
        ("uptime", f"{y}y {m}m {d}d"), ("public repos", str(u["repositories"]["totalCount"])),
        ("stars", str(sum(r["stargazerCount"] for r in repos))),
        ("commits, past year", str(u["contributionsCollection"]["totalCommitContributions"])),
        ("followers", str(u["followers"]["totalCount"])),
    ]
    f = 'font-family="Monaspace Neon,JetBrains Mono,Menlo,Consolas,monospace"'
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="236" viewBox="0 0 830 236" role="img" font-size="12">',
         '<title>GitHub status, shown as a terminal</title>',
         '<style>@font-face{font-family:"Monaspace Neon";src:url(data:font/woff2;base64,' + FONT + ') format("woff2")}</style>',
         '<rect x="0.5" y="0.5" width="829" height="235" rx="10" fill="#0A060D" stroke="#34304B"/>',
         '<rect x="0.5" y="0.5" width="829" height="32" rx="10" fill="#130F27"/><rect x="0.5" y="20" width="829" height="13" fill="#130F27"/>',
         '<line x1="0" y1="32.5" x2="830" y2="32.5" stroke="#34304B"/>',
         '<circle cx="22" cy="16.5" r="5" fill="#B6664F" opacity=".85"/><circle cx="40" cy="16.5" r="5" fill="#BFA065" opacity=".85"/><circle cx="58" cy="16.5" r="5" fill="#5B9D9D" opacity=".85"/>',
         f'<text x="415" y="20.5" fill="#75718B" {f} font-size="11" text-anchor="middle">rafet@github: ~/status</text>',
         f'<text x="24" y="58" {f} xml:space="preserve"><tspan fill="#5B9D9D">$</tspan><tspan fill="#C6CDD6"> status --public</tspan></text>',
         f'<text x="24" y="84" fill="#BFA065" {f} font-size="11" letter-spacing="2">ACCOUNT</text><line x1="100" y1="80.5" x2="395" y2="80.5" stroke="#34304B"/>',
         f'<text x="440" y="84" fill="#BFA065" {f} font-size="11" letter-spacing="2">LANGUAGES</text><line x1="530" y1="80.5" x2="806" y2="80.5" stroke="#34304B"/>']
    for i, (k, v) in enumerate(rows):
        yy = 108 + i * 22
        o.append(f'<text x="24" y="{yy}" fill="#75718B" {f}>{escape(k)}</text>')
        o.append(f'<line x1="172" y1="{yy - 3}" x2="{395 - 8 - 8 * len(v)}" y2="{yy - 3}" stroke="#34304B" stroke-dasharray="1 4" stroke-linecap="round"/>')
        o.append(f'<text x="395" y="{yy}" fill="#C6CDD6" {f} text-anchor="end">{escape(v)}</text>')
    for i, (k, v) in enumerate(top):
        yy = 108 + i * 22
        pct = round(100 * v / tot)
        n = max(1, round(pct / 5))
        o.append(f'<text x="440" y="{yy}" fill="#C6CDD6" {f}>{escape(k)}</text>')
        for c in range(20):
            o.append(f'<rect x="{530 + c * 11}" y="{yy - 10}" width="8" height="11" rx="1.5" fill="{"#5B9D9D" if c < n else "#1c1730"}"/>')
        o.append(f'<text x="806" y="{yy}" fill="#75718B" {f} text-anchor="end">{pct}%</text>')
    o.append(f'<text x="24" y="224" {f}><tspan fill="#5B9D9D">$</tspan></text><rect x="38" y="213" width="7" height="13" fill="#C6CDD6" opacity=".75"/>')
    o.append(f'<text x="806" y="224" fill="#554E6C" {f} font-size="11" text-anchor="end">public GitHub data, updated every 6 hours</text>')
    o.append("</svg>\n")
    return "\n".join(o)


if __name__ == "__main__":
    assert age(date(2025, 9, 13), date(2026, 11, 30)) == (1, 2, 17)
    assert age(date(2025, 12, 31), date(2026, 3, 1)) == (0, 2, 1)
    u = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + Q]))["data"]["user"]
    out = svg(u, datetime.now(timezone.utc).date())
    import xml.etree.ElementTree as ET
    ET.fromstring(out)  # fail loudly on malformed SVG
    (pathlib.Path(__file__).resolve().parent.parent / "assets" / "status.svg").write_text(out)
