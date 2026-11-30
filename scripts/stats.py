"""Writes assets/status.svg from public GitHub data. Needs `gh` and GH_TOKEN."""
import json, subprocess, calendar, pathlib
from datetime import date, datetime, timezone
from html import escape

U = "JlassiRafet"
Q = '''{user(login:"%s"){createdAt followers{totalCount}
 contributionsCollection{totalCommitContributions}
 repositories(privacy:PUBLIC,ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}''' % U
COLORS = ["#E0558F", "#5AC0C3", "#F2A24B", "#9A8FD8", "#C6CDD6"]  # banner palette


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
    cells = [
        (f"{y}y {m}m {d}d", "uptime"), (str(u["repositories"]["totalCount"]), "public repos"),
        (str(sum(r["stargazerCount"] for r in repos)), "stars"),
        (str(u["contributionsCollection"]["totalCommitContributions"]), "commits, past year"),
        (str(u["followers"]["totalCount"]), "followers"),
    ]
    f = 'font-family="JetBrains Mono,Fira Code,Menlo,Consolas,monospace"'
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="830" height="176" viewBox="0 0 830 176" role="img">',
         '<title>GitHub status</title><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1">'
         '<stop offset="0" stop-color="#1b1433"/><stop offset="1" stop-color="#100B14"/></linearGradient></defs>',
         '<rect x="0.5" y="0.5" width="829" height="175" rx="12" fill="url(#b)" stroke="#2B2A4E"/>',
         f'<text x="24" y="30" fill="#5AC0C3" {f} font-size="11" letter-spacing="3">STATUS</text>',
         f'<text x="806" y="30" fill="#6f6a8a" {f} font-size="11" text-anchor="end">public GitHub data, updated every 6 hours</text>']
    for i, (v, l) in enumerate(cells):
        x = 24 + i * 156
        o.append(f'<text x="{x}" y="76" fill="{COLORS[i]}" {f} font-size="22" font-weight="700">{escape(v)}</text>')
        o.append(f'<text x="{x}" y="96" fill="#8f8aa8" {f} font-size="11">{escape(l)}</text>')
    x = 24.0
    for i, (_, v) in enumerate(top):
        w = max(v / tot * 782, 3)
        o.append(f'<rect x="{x:.1f}" y="118" width="{w:.1f}" height="8" fill="{COLORS[i]}"/>')
        x += w
    o.append('<rect x="24" y="118" width="782" height="8" rx="4" fill="none" stroke="#100B14" stroke-width="3"/>')
    for i, (k, v) in enumerate(top):
        lx = 24 + i * 156
        o.append(f'<circle cx="{lx + 4}" cy="150" r="4" fill="{COLORS[i]}"/>')
        o.append(f'<text x="{lx + 14}" y="154" fill="#C6CDD6" {f} font-size="11">{escape(k)} {round(100 * v / tot)}%</text>')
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
