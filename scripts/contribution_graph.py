"""Draws assets/contribution-graph.svg from the GitHub contribution calendar.

Runs in a GitHub Action every day. Needs GH_TOKEN (the Action's GITHUB_TOKEN is enough).
"""
import datetime
import json
import os
import urllib.request

USER = os.environ.get("GH_USER", "LynzTighers")
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""

BG, TEXT, MUTED, ACCENT = "#1A1B27", "#C0CAF5", "#7A80A8", "#A78BFA"
LEVELS = ["#262838", "#4C3D7A", "#6E55B8", "#8E70E8", "#C4B5FD"]
CELL, GAP, LEFT, TOP = 13, 3, 40, 58


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "contribution-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def level(count, top):
    if count == 0:
        return 0
    return min(4, 1 + int(3 * count / max(top, 1)))


def draw(cal):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    top = max((d["contributionCount"] for d in days), default=0)
    active = sum(1 for d in days if d["contributionCount"])
    best = max(days, key=lambda d: d["contributionCount"]) if days else None
    width = LEFT + len(weeks) * (CELL + GAP) + 20
    height = TOP + 7 * (CELL + GAP) + 44
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
           f'<title>{cal["totalContributions"]} contributions in the last year</title>',
           f'<rect width="{width}" height="{height}" rx="10" fill="{BG}"/>',
           '<style>text{font-family:"Segoe UI",Ubuntu,Helvetica,Arial,sans-serif}</style>',
           f'<text x="{LEFT}" y="30" font-size="17" font-weight="600" fill="{ACCENT}">{cal["totalContributions"]} contributions in the last year</text>',
           f'<text x="{width - 20}" y="30" font-size="12" text-anchor="end" fill="{MUTED}">{active} active days'
           + (f' · best day {best["contributionCount"]} on {fmt(best["date"])}' if best and top else '') + '</text>']
    last_month = None
    for i, w in enumerate(weeks):
        x = LEFT + i * (CELL + GAP)
        first = datetime.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and i < len(weeks) - 2:
            out.append(f'<text x="{x}" y="{TOP - 8}" font-size="11" fill="{MUTED}">{first.strftime("%b")}</text>')
            last_month = first.month
        for d in w["contributionDays"]:
            wd = (datetime.date.fromisoformat(d["date"]).weekday() + 1) % 7  # Sunday = 0
            y = TOP + wd * (CELL + GAP)
            c = d["contributionCount"]
            out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{LEVELS[level(c, top)]}">'
                       f'<title>{c} on {d["date"]}</title></rect>')
    for wd, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="{LEFT - 8}" y="{TOP + wd * (CELL + GAP) + 10}" font-size="10" text-anchor="end" fill="{MUTED}">{name}</text>')
    ly = TOP + 7 * (CELL + GAP) + 18
    lx = width - 20 - 5 * (CELL + GAP) - 34
    out.append(f'<text x="{lx - 6}" y="{ly + 10}" font-size="10" text-anchor="end" fill="{MUTED}">Less</text>')
    for k, col in enumerate(LEVELS):
        out.append(f'<rect x="{lx + k * (CELL + GAP)}" y="{ly}" width="{CELL}" height="{CELL}" rx="3" fill="{col}"/>')
    out.append(f'<text x="{lx + 5 * (CELL + GAP) + 2}" y="{ly + 10}" font-size="10" fill="{MUTED}">More</text>')
    out.append(f'<text x="{LEFT}" y="{ly + 10}" font-size="10" fill="{MUTED}">Updated {datetime.date.today().isoformat()}</text>')
    out.append('</svg>')
    return "\n".join(out)


def fmt(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%b ") + str(d.day)


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    with open("assets/contribution-graph.svg", "w", encoding="utf-8") as f:
        f.write(draw(fetch()))
    print("wrote assets/contribution-graph.svg")
