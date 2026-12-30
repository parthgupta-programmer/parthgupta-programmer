#!/usr/bin/env python3
"""Six soldiers shoot your GitHub contribution graph. Writes an animated SVG."""
import argparse, datetime as dt, json, math, os, random, urllib.request

LEVELS = ["#5c2350", "#9c2a6e", "#dd338c", "#ff52ae"]   # low -> high activity
PITCH, CELL, LEFT, TOP = 16, 12, 20, 18
NAMES = {"FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

def fetch(user, token):
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
             "weeks{contributionDays{date contributionLevel}}}}}}")
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": user}}).encode(),
        {"Authorization": f"bearer {token}"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        raise SystemExit(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[(dt.date.fromisoformat(d["date"]), NAMES.get(d["contributionLevel"], 0))
             for d in w["contributionDays"]] for w in weeks]

def demo():
    random.seed(7)
    today = dt.date.today()
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    weeks = []
    for i in range((today - start).days + 1):
        if i % 7 == 0:
            weeks.append([])
        level = random.choice([1, 1, 2, 3, 4]) if random.random() < 0.1 + i / 1200 else 0
        weeks[-1].append((start + dt.timedelta(i), level))
    return weeks

SQUAD = ["#38e1ff", "#7cff6b", "#ffd23f", "#ff8a3d", "#ff4f7b", "#b98cff"]

def soldier(color, aim_anim, flash_anim):
    """A commando with feet at (0,0); the rifle pivots at the shoulder (0,-28)."""
    return (
        '<path d="M-8-14h7l-2 11h-7zM1-14h7l2 11h-7z" fill="url(#uni)"/>'
        '<path d="M-11-4h8v4h-10zM3-4h8l2 4H3z" fill="#1b1f2a" stroke="#596275" stroke-width=".6"/>'
        '<rect x="-13" y="-31" width="7" height="14" rx="3" fill="#34402c"/>'
        '<path d="M-9-31q9-4 18 0l-1 18H-8z" fill="url(#uni)"/>'
        '<path d="M-6-29h12v12H-6z" fill="#2b3524"/><path d="M-5-23h4v5h-4zM1-23h4v5H1z" fill="#56683f"/>'
        f'<rect x="-8" y="-16" width="16" height="3" fill="#161a22"/><rect x="-2" y="-16" width="4" height="3" fill="{color}"/>'
        f'<path d="M-6-32H6L3-27l-3-2-3 2z" fill="{color}"/>'
        '<circle cy="-37" r="6.5" fill="#f2b98d"/><path d="M-4-37h3M1-37h3" stroke="#1b1f2a" stroke-width="1.8"/>'
        '<path d="M-2-33h4" stroke="#8a4b32"/>'
        '<path d="M-9-38Q-8-49 0-49T9-38Z" fill="url(#helm)"/><rect x="-10" y="-39.5" width="20" height="2.5" rx="1" fill="#2b3524"/>'
        f'<path d="M-8-43Q0-46 8-43" stroke="{color}" stroke-width="2" fill="none"/>'
        f'<g transform="rotate(-90 0 -28)">{aim_anim}'
        '<path d="M-6-28h6v7h-4z" fill="#161a22"/><rect x="-7" y="-30" width="21" height="5" rx="1" fill="#2a3040" stroke="#8893ab" stroke-width=".6"/>'
        '<path d="M14-28.5h9" stroke="#aab4cc" stroke-width="2.4"/><path d="M5-25l2 7h4l-1-7z" fill="#161a22"/>'
        f'<rect x="1" y="-33" width="8" height="2.5" rx="1" fill="{color}"/>'
        '<path d="M-3-27L5-24L10-26" stroke="#5f7446" stroke-width="4" fill="none" stroke-linecap="round"/>'
        '<circle cx="10" cy="-26" r="2.3" fill="#f2b98d"/>'
        f'<path d="M23-28l5-6 1 4 7 2-7 2-1 4z" fill="#fff3b0" stroke="{color}" opacity="0">{flash_anim}</path></g>')

def build(weeks, speed, mark):
    last = weeks[-1][-1][0]
    base = last.year * 12 + last.month - 1 - 11          # first of the 12 months shown
    cols, targets = [[] for _ in range(6)], [[] for _ in range(6)]
    for x, week in enumerate(weeks):
        mid = week[len(week) // 2][0]
        g = min(11, max(0, mid.year * 12 + mid.month - 1 - base)) // 2
        cols[g].append(x)
        for date, level in week:
            cx = LEFT + x * PITCH + CELL / 2
            cy = TOP + (date.weekday() + 1) % 7 * PITCH + CELL / 2
            if level:
                targets[g].append((cx, cy, LEVELS[level - 1]))

    shot, flight = 0.4 / speed, 0.3 / speed
    lead, hold = 0.6, 3.0
    total = lead + max(1, max(map(len, targets))) * shot + hold
    width, height = LEFT * 2 + len(weeks) * PITCH - 4, TOP + 7 * PITCH + 126
    ground = height - 30
    k = lambda t: f"{t / total:.5f}"
    dur = f'dur="{total:.2f}s" repeatCount="indefinite"'

    def anim(attr, frames, mode="discrete"):
        return (f'<animate attributeName="{attr}" calcMode="{mode}" {dur} '
                f'keyTimes="{";".join(k(t) for t, _ in frames)}" '
                f'values="{";".join(str(v) for _, v in frames)}"/>')

    def grad(name, top, bottom):
        return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
           "<defs>" + grad("sky", "#050816", "#1b1140") + grad("uni", "#7d9656", "#44552f")
           + grad("helm", "#8aa35f", "#3c4a2b") + grad("soil", "#221a3d", "#0a0818")
           + '<radialGradient id="glow"><stop stop-color="#ff5e62" stop-opacity=".45"/><stop offset="1" stop-color="#ff5e62" stop-opacity="0"/></radialGradient></defs>',
           f'<rect width="{width}" height="{height}" rx="14" fill="url(#sky)"/>',
           f'<ellipse cx="{width / 2}" cy="{ground}" rx="{width / 2}" ry="70" fill="url(#glow)"/>']
    rng = random.Random(3)
    for i in range(70):
        twinkle = (f'<animate attributeName="opacity" values=".15;1;.15" dur="{rng.uniform(2, 5):.1f}s" repeatCount="indefinite"/>'
                   if i % 3 == 0 else "")
        out.append(f'<circle cx="{rng.uniform(8, width - 8):.0f}" cy="{rng.uniform(5, ground - 40):.0f}" '
                   f'r="{rng.choice([.5, .7, 1.1])}" fill="#fff" opacity=".45">{twinkle}</circle>')

    cells = [f'<rect x="{LEFT + x * PITCH}" y="{TOP + (d.weekday() + 1) % 7 * PITCH}" width="{CELL}" height="{CELL}" rx="3" '
             f'fill="#8fa8ff" fill-opacity=".09" stroke="#8fa8ff" stroke-opacity=".12"/>'
             for x, week in enumerate(weeks) for d, _ in week]
    floor = [f'<path d="M0 {ground}H{width}V{height - 14}q0 14-14 14H14Q0 {height} 0 {height - 14}Z" fill="url(#soil)"/>',
             f'<path d="M0 {ground}H{width}" stroke="#ff5e62" stroke-opacity=".7" stroke-width="1.5"/>']
    men, fx = [], []

    for g in range(6):
        if not cols[g]:
            continue
        color = SQUAD[g]
        left = LEFT + cols[g][0] * PITCH - 2
        span = len(cols[g]) * PITCH
        sx = left + span / 2
        sy = ground - 28 * 1.35
        cells.append(f'<rect x="{left + 3}" y="{TOP - 12}" width="{span - 6}" height="3" rx="1.5" fill="{color}" opacity=".85"/>')
        aim, flash = [(0, "-90 0 -28")], [(0, 0)]
        for n, (tx, ty, fill) in enumerate(targets[g]):
            t0 = lead + n * shot
            t1 = t0 + flight
            rad = math.atan2(ty - sy, tx - sx)
            deg = math.degrees(rad)
            a = f"{sx + 32 * math.cos(rad):.1f},{sy + 32 * math.sin(rad):.1f}"
            b = f"{tx:.1f},{ty:.1f}"
            aim.append((t0, f"{deg:.1f} 0 -28"))
            flash += [(t0, 1), (t0 + min(0.09, shot / 3), 0)]
            fx.append(
                f'<g opacity="0">{anim("opacity", [(0, 0), (t0, 1), (t1, 0)])}'
                f'<animateTransform attributeName="transform" type="translate" {dur} '
                f'keyTimes="0;{k(t0)};{k(t1)};1" values="{a};{a};{b};{b}"/>'
                f'<g transform="rotate({deg:.1f})"><path d="M-24 0L-4-2.2V2.2Z" fill="{color}" opacity=".55"/>'
                f'<path d="M6 0L-2-3L0 0L-2 3Z" fill="#fff"/><path d="M-9-3.5L-4 0L-9 3.5" stroke="{color}" stroke-width="1.6" fill="none"/></g></g>')
            cells.append(f'<g opacity="0">{anim("opacity", [(0, 0), (t1, 1)])}'
                         f'<rect x="{tx - 8}" y="{ty - 8}" width="16" height="16" rx="5" fill="{fill}" opacity=".28"/>'
                         f'<rect x="{tx - 6}" y="{ty - 6}" width="{CELL}" height="{CELL}" rx="3" fill="{fill}"/>'
                         + (f'<circle cx="{tx}" cy="{ty}" r="3.2" fill="none" stroke="#fff"/><circle cx="{tx}" cy="{ty}" r="1.1" fill="#fff"/>' if mark == "target" else
                            f'<path d="M{tx - 3} {ty}l2 2.5l4-5" fill="none" stroke="#fff" stroke-width="1.6"/>' if mark == "check" else "")
                         + '</g>')
            end = t1 + 0.35
            fade = [(0, 0), (t1, 0), (t1, 1), (end, 0), (total, 0)]
            fx.append(f'<circle cx="{tx}" cy="{ty}" r="3" fill="none" stroke="#ff52ae" stroke-width="2" opacity="0">'
                      f'{anim("opacity", fade, "linear")}{anim("r", [(0, 3), (t1, 3), (end, 16), (total, 16)], "linear")}</circle>')

        aim_anim = (f'<animateTransform attributeName="transform" type="rotate" calcMode="discrete" {dur} '
                    f'keyTimes="{";".join(k(t) for t, _ in aim)}" values="{";".join(v for _, v in aim)}"/>')
        label = " – ".join(dt.date(2000, (base + m) % 12 + 1, 1).strftime("%b") for m in (g * 2, g * 2 + 1))
        done = lead + max(1, len(targets[g])) * shot
        men.append(
            f'<ellipse cx="{sx}" cy="{ground + 1}" rx="30" ry="5" fill="{color}" opacity=".3"/>'
            f'<g transform="translate({sx} {ground}) scale(1.35)">{soldier(color, aim_anim, anim("opacity", flash))}</g>'
            f'<text x="{sx}" y="{ground + 14}" text-anchor="middle" font-family="Segoe UI,Helvetica,sans-serif" font-size="11" font-weight="700" fill="{color}">{label}</text>'
            f'<rect x="{sx - 30}" y="{ground + 19}" width="60" height="4" rx="2" fill="#fff" opacity=".12"/>'
            f'<rect x="{sx - 30}" y="{ground + 19}" width="0" height="4" rx="2" fill="{color}">'
            f'{anim("width", [(0, 0), (lead, 0), (done, 60), (total, 60)], "linear")}</rect>')

    return "\n".join(out + cells + floor + men + fx + ["</svg>"])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--user", default=os.getenv("GITHUB_REPOSITORY_OWNER"))
    p.add_argument("--speed", type=float, default=float(os.getenv("SPEED") or 1), help="1 = normal, 2 = twice as fast")
    p.add_argument("--mark", choices=["target", "check", "none"], default=os.getenv("MARK") or "target")
    p.add_argument("--out", default="dist/soldiers.svg")
    p.add_argument("--demo", action="store_true", help="use fake data (no token needed)")
    a = p.parse_args()
    if not 0.1 <= a.speed <= 10:
        p.error("speed must be between 0.1 and 10")
    token = os.getenv("GITHUB_TOKEN")
    if not a.demo and not (a.user and token):
        p.error("set --user and GITHUB_TOKEN, or use --demo")
    weeks = demo() if a.demo else fetch(a.user, token)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(build(weeks, a.speed, a.mark))
