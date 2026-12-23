"""Build assets/contributions.svg from a user's public GitHub contribution calendar.

Needs no token: it reads https://github.com/users/<user>/contributions.
Usage: python contributions.py <user> <output.svg>
"""
import datetime as dt
import re
import sys
import urllib.request

user = sys.argv[1] if len(sys.argv) > 1 else "ZoniBoy00"
out = sys.argv[2] if len(sys.argv) > 2 else "assets/contributions.svg"

req = urllib.request.Request(
    f"https://github.com/users/{user}/contributions",
    headers={"User-Agent": "profile-readme", "Accept": "text/html"},
)
html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")

cells = sorted(re.findall(r'data-date="([\d-]+)"[^>]*data-level="(\d)"', html))
if not cells:
    cells = sorted((d, l) for l, d in re.findall(r'data-level="(\d)"[^>]*data-date="([\d-]+)"', html))
if not cells:
    sys.exit("no contribution cells found")
m = re.search(r"([\d,]+)\s+contributions\s+in the last year", html)
total = m.group(1) if m else "0"

AC, BG, LINE, MUT, TX = "#BD93F9", "#0C0C0D", "#2B2B30", "#6E727B", "#F2F3F5"
LEVEL = ["#1A1A22", "#3B2A5E", "#6B46A8", "#9A6FE0", "#D2B4FF"]
S, P, X0, Y0 = 22, 28, 70, 146  # cell size, pitch, grid origin
SKEW = 13  # degrees, same lean as the dividers

first = dt.date.fromisoformat(cells[0][0])
first -= dt.timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
rects, months = [], {}
for d, lvl in cells:
    day = dt.date.fromisoformat(d)
    wk, row = (day - first).days // 7, (day.weekday() + 1) % 7
    rects.append(f'<rect x="{X0 + wk * P}" y="{Y0 + row * P}" width="{S}" height="{S}" rx="3" fill="{LEVEL[int(lvl)]}"/>')
    if row == 0 and day.day <= 7:
        months[(day.year, day.month)] = X0 + wk * P
weeks = (dt.date.fromisoformat(cells[-1][0]) - first).days // 7 + 1
W, H = X0 + weeks * P + 90, Y0 + 7 * P + 50
shear = Y0 + 3 * P  # skew pivots on the middle row so the grid stays centred
month_txt = "".join(
    f'<text x="{x - 0.2309 * (Y0 - 14 - shear)}" y="{Y0 - 14}" class="u">{dt.date(y, mo, 1).strftime("%b").upper()}</text>'
    for (y, mo), x in months.items()
)
legend = "".join(f'<rect x="{W - 330 + i * 30}" y="{H - 42}" width="22" height="22" rx="4" fill="{c}"/>' for i, c in enumerate(LEVEL))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"><title>{total} contributions in the last year</title>
<defs><style>
text{{font-family:Bahnschrift,'DIN Alternate','Barlow Semi Condensed','Segoe UI',Arial,sans-serif}}
.m{{fill:{MUT};font-size:20px;font-weight:700;letter-spacing:2px}}
.h{{fill:{TX};font-size:38px;font-weight:700;letter-spacing:3px}}
.u{{fill:{MUT};font-size:17px;font-weight:700;letter-spacing:2px}}
.in{{animation:fi 1.4s ease-out both}}@keyframes fi{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.sweep{{display:none}}}}
</style>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#151517"/><stop offset="1" stop-color="{BG}"/></linearGradient>
<linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="-220" y1="0" x2="0" y2="0"><stop offset="0" stop-color="{AC}" stop-opacity="0"/><stop offset=".8" stop-color="{AC}" stop-opacity=".25"/><stop offset=".93" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
<animateTransform attributeName="gradientTransform" type="translate" values="0 0;{W + 300} 0;{W + 300} 0" keyTimes="0;.6;1" dur="6s" repeatCount="indefinite"/></linearGradient>
<clipPath id="grid" transform="skewX(-{SKEW}) translate({0.2309 * shear} 0)">{"".join(rects)}</clipPath>
<radialGradient id="glow"><stop offset="0" stop-color="{AC}" stop-opacity=".16"/><stop offset="1" stop-color="{AC}" stop-opacity="0"/></radialGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="26"/></clipPath></defs>
<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#bg)"/>
<circle cx="{W - 120}" cy="40" r="300" fill="url(#glow)"/></g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="26" fill="none" stroke="{LINE}"/>
<text x="46" y="56" class="m">GITHUB ACTIVITY</text>
<text x="46" y="98" class="h">{total} CONTRIBUTIONS <tspan class="u">IN THE LAST YEAR</tspan></text>
{month_txt}
<g class="in" transform="skewX(-{SKEW}) translate({0.2309 * shear} 0)">{"".join(rects)}</g>
<rect class="sweep" clip-path="url(#grid)" x="0" y="0" width="{W}" height="{H}" fill="url(#sweep)"/>
<text x="{W - 340}" y="{H - 24}" class="u" text-anchor="end">LESS</text>{legend}<text x="{W - 160}" y="{H - 24}" class="u">MORE</text>
</svg>'''
open(out, "w", encoding="utf-8").write(svg)
print(f"{len(cells)} days, {total} contributions -> {out}")
