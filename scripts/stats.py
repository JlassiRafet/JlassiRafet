"""Rewrites the STATS block in README.md from public GitHub data. Needs `gh` and GH_TOKEN."""
import json, re, subprocess, calendar, pathlib
from datetime import date, datetime, timezone

U = "JlassiRafet"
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


def plural(n, w):
    return f"{n} {w}" + ("" if n == 1 else "s")


def block(u, today):
    created = datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00")).date()
    y, m, d = age(created, today)
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    tot = sum(langs.values()) or 1
    top = " · ".join(f"{k} {round(100 * v / tot)}%" for k, v in sorted(langs.items(), key=lambda kv: -kv[1])[:5])
    c = u["contributionsCollection"]["totalCommitContributions"]
    return (
        "| Uptime | Public repos | Stars | Commits, past year | Followers |\n"
        "|:--:|:--:|:--:|:--:|:--:|\n"
        f"| {plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')} | {u['repositories']['totalCount']} | "
        f"{sum(r['stargazerCount'] for r in repos)} | {c} | {u['followers']['totalCount']} |\n\n"
        f"Top languages: {top}"
    )


if __name__ == "__main__":
    assert age(date(2025, 9, 13), date(2026, 11, 30)) == (1, 2, 17)
    assert age(date(2025, 12, 31), date(2026, 3, 1)) == (0, 2, 1)
    u = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + Q]))["data"]["user"]
    p = pathlib.Path(__file__).resolve().parent.parent / "README.md"
    new = re.sub(r"(<!--STATS:START-->\n).*?(\n<!--STATS:END-->)",
                 lambda m: m.group(1) + block(u, datetime.now(timezone.utc).date()) + m.group(2),
                 p.read_text(), flags=re.S)
    p.write_text(new)
