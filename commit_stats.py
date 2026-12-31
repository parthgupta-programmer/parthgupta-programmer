#!/usr/bin/env python3
"""Three side-by-side charts: commit time of day, weekday, and languages. Writes dist/habits.svg."""
import argparse, datetime as dt, json, os, random, urllib.request
from html import escape
from zoneinfo import ZoneInfo

def gql(query, token, **variables):
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(), {"Authorization": f"bearer {token}"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]

def pages(query, token, path, **variables):
    """Yield every item of a paginated connection."""
    after = None
    while True:
        node = gql(query, token, after=after, **variables)
        for key in path:
            node = (node or {}).get(key)
        if not node:
            return
        yield from node["nodes"]
        if not node["pageInfo"]["hasNextPage"]:
            return
        after = node["pageInfo"]["endCursor"]

def fetch(user, token):
    uid = gql("query($u:String!){user(login:$u){id}}", token, u=user)["user"]["id"]
    repos = list(pages(
        "query($u:String!,$after:String){user(login:$u){repositories(first:100,after:$after,ownerAffiliations:OWNER,"
        "privacy:PUBLIC,isFork:false){pageInfo{hasNextPage endCursor} nodes{name primaryLanguage{name}}}}}",
        token, ("user", "repositories"), u=user))
    history = ("query($u:String!,$r:String!,$id:ID!,$after:String){repository(owner:$u,name:$r){defaultBranchRef{target{"
               "... on Commit{history(first:100,after:$after,author:{id:$id}){pageInfo{hasNextPage endCursor} nodes{committedDate}}}}}}}")
    dates = []
    for repo in repos:
        for c in pages(history, token, ("repository", "defaultBranchRef", "target", "history"), u=user, r=repo["name"], id=uid):
            dates.append(dt.datetime.fromisoformat(c["committedDate"].replace("Z", "+00:00")))
    return dates, [r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]]

def demo():
    random.seed(4)
    start = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    dates = [start + dt.timedelta(hours=random.randrange(8700)) for _ in range(240)]
    return dates, ["Python"] * 6 + ["JavaScript"] * 3 + ["CSS", "HTML"]

INK = "#a5d6ff"   # light blue used for all text and bars (was white)

def column(x, heading, rows, unit):
    total = sum(n for _, n in rows) or 1
    text = lambda tx, y, s, end=False: (f'<text x="{tx}" y="{y}" xml:space="preserve"'
                                        f'{" text-anchor=\"end\"" if end else ""}>{escape(str(s))}</text>')
    b = [f'<rect x="{x}" width="290" height="206" rx="6" fill="#161b22"/>', text(x + 10, 28, heading)]
    for i, (label, n) in enumerate(rows):
        y, pct = 62 + i * 20, 100 * n / total
        b.append(text(x + 10, y, label[:14]) + text(x + 157, y, f"{n} {unit}", True)
                 + f'<rect x="{x + 164}" y="{y - 11}" width="70" height="15" fill="url(#dots)"/>'
                 f'<rect x="{x + 164}" y="{y - 11}" width="{70 * pct / 100:.1f}" height="15" fill="{INK}"/>'
                 + text(x + 282, y, f"{round(pct, 2)}%", True))
    return "".join(b)

def build(dates, languages, zone):
    local = [d.astimezone(zone) for d in dates]
    part = lambda a, z: sum(a <= d.hour < z for d in local)
    times = [("🌞 Morning", part(6, 12)), ("🌆 Daytime", part(12, 18)), ("🌃 Evening", part(18, 24)), ("🌙 Night", part(0, 6))]
    names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    week = [(name, sum(d.weekday() == i for d in local)) for i, name in enumerate(names)]
    counts = sorted(((l, languages.count(l)) for l in set(languages)), key=lambda p: (-p[1], p[0]))[:7]

    if dates:
        early = times[0][1] + times[1][1] >= times[2][1] + times[3][1]
        h1 = "I’m an early 🐤" if early else "I’m a night 🦉"
        h2 = f"📅 I’m Most Productive on {max(week, key=lambda p: p[1])[0]}s"
    else:
        h1 = h2 = "No commits yet"
    h3 = f"My 💖 languages {counts[0][0]}" if counts else "No languages yet"
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 888 206" width="888" height="206">'
            f'<style>text{{font:11px Consolas,Menlo,"DejaVu Sans Mono",monospace;fill:{INK}}}</style>'
            '<defs><pattern id="dots" width="3" height="3" patternUnits="userSpaceOnUse">'
            f'<rect width="1.2" height="1.2" fill="{INK}" opacity=".7"/></pattern></defs>'
            + column(0, h1, times, "commits") + column(299, h2, week, "commits") + column(598, h3, counts, "repos")
            + "</svg>")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo", action="store_true", help="use made-up data")
    a = p.parse_args()
    if a.demo:
        dates, languages = demo()
    else:
        dates, languages = fetch(os.environ["GITHUB_REPOSITORY_OWNER"], os.environ["GITHUB_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    with open("dist/habits.svg", "w", encoding="utf-8") as f:
        f.write(build(dates, languages, ZoneInfo(os.getenv("TIMEZONE") or "Asia/Kolkata")))
