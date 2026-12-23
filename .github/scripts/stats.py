"""Build assets/card-stats.svg and assets/card-languages.svg from the GitHub API.

Uses GITHUB_TOKEN if set, otherwise unauthenticated requests.
Usage: python stats.py <user> <assets-dir>
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from xml.sax.saxutils import escape

user = sys.argv[1] if len(sys.argv) > 1 else "ZoniBoy00"
out = sys.argv[2] if len(sys.argv) > 2 else "assets"

HEAD = {"User-Agent": "profile-readme", "Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"):
    HEAD["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=HEAD), timeout=30))


me = get(f"https://api.github.com/users/{user}")
repos, page = [], 1
while True:
    chunk = get(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}")
    repos += chunk
    if len(chunk) < 100:
        break
    page += 1
own = [r for r in repos if not r["fork"]]

langs = {}  # primary language per repo: one big repo should not drown out the rest
for r in own:
    if r["language"]:
        langs[r["language"]] = langs.get(r["language"], 0) + 1

html = urllib.request.urlopen(urllib.request.Request(
    f"https://github.com/users/{user}/contributions", headers={"User-Agent": "profile-readme"}), timeout=30).read().decode()
m = re.search(r"([\d,]+)\s+contributions\s+in the last year", html)
contribs = m.group(1) if m else "0"

stars = sum(r["stargazers_count"] for r in own)
forks = sum(r["forks_count"] for r in own)
years = (dt.date.today() - dt.date.fromisoformat(me["created_at"][:10])).days // 365
stats = [(str(len(own)), "Repositories"), (f"{stars}", "Stars earned"), (contribs, "Contributions"), (f"{years}y", "On GitHub")]

BG, LINE, MUT, TX = "#0C0C0D", "#2B2B30", "#8A8E98", "#F2F3F5"
FONT = "font-family=\"Bahnschrift,'DIN Alternate','Barlow Semi Condensed','Segoe UI',Arial,sans-serif\""
COLORS = {"TypeScript": "#3178C6", "JavaScript": "#F1E05A", "Python": "#3572A5", "Rust": "#DEA584", "C#": "#178600",
          "Lua": "#6B7FD7", "Go": "#00ADD8", "Java": "#B07219", "C": "#9AA0A6", "C++": "#F34B7D", "Shell": "#89E051",
          "PHP": "#8892BF", "HTML": "#E34C26", "CSS": "#9B6BDF", "Dockerfile": "#384D54"}
GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" '
         'numOctaves="2" seed="7" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/><feComponentTransfer>'
         '<feFuncA type="table" tableValues="0 0.06"/></feComponentTransfer></filter>')


def frame(uid, ac, title, kicker, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="400" viewBox="0 0 800 400" role="img"><title>{escape(title)}</title>
<defs>{GRAIN}<style>
.f{{animation:fl 9s ease-in-out infinite}}@keyframes fl{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-22px,16px)}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:gr 1.4s cubic-bezier(.2,.8,.2,1) both}}@keyframes gr{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<linearGradient id="{uid}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#151517"/><stop offset="1" stop-color="{BG}"/></linearGradient>
<radialGradient id="{uid}g"><stop offset="0" stop-color="{ac}" stop-opacity=".42"/><stop offset=".5" stop-color="{ac}" stop-opacity=".14"/><stop offset="1" stop-color="{ac}" stop-opacity="0"/></radialGradient>
<clipPath id="{uid}c"><rect width="800" height="400" rx="26"/></clipPath></defs>
<g clip-path="url(#{uid}c)"><rect width="800" height="400" fill="url(#{uid}bg)"/>
<circle class="f" cx="680" cy="60" r="280" fill="url(#{uid}g)"/>
<text x="48" y="74" {FONT} font-size="21" font-weight="700" letter-spacing="5" fill="{ac}">{escape(kicker.upper())}</text>
<text x="46" y="128" {FONT} font-size="52" font-weight="800" fill="{TX}">{escape(title)}</text>
{body}
<rect width="800" height="400" filter="url(#grain)"/><rect width="800" height="6" fill="{ac}"/></g>
<rect x=".5" y=".5" width="799" height="399" rx="26" fill="none" stroke="{LINE}"/></svg>'''


# ---- stats card: 2x2 grid, label above number so wide fallback fonts cannot overlap
ac, cells = "#BD93F9", ""
for i, (v, label) in enumerate(stats):
    x, y = 48 + (i % 2) * 360, 164 + (i // 2) * 108
    cells += (f'<g transform="translate({x},{y})"><rect width="328" height="90" rx="16" fill="#fff" fill-opacity=".04" stroke="{ac}" stroke-opacity=".3"/>'
              f'<text x="24" y="76" {FONT} font-size="42" font-weight="800" fill="{TX}">{escape(v)}</text>'
              f'<text x="24" y="30" {FONT} font-size="17" font-weight="700" letter-spacing="3" fill="{ac}">{escape(label.upper())}</text></g>')
open(os.path.join(out, "card-stats.svg"), "w", encoding="utf-8").write(frame("st", ac, "GitHub stats", "Numbers", cells))

# ---- languages card: bars by number of repos per primary language
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
rest = total - sum(v for _, v in top)
rows = top + ([("Other", rest)] if rest > 0 else [])
mx = max(v for _, v in rows)
ac2, body = "#8BE9FD", ""
for i, (name, v) in enumerate(rows):
    y = 160 + i * 32
    w = max(6, 380 * v / mx)
    col = COLORS.get(name, "#6E727B")
    body += (f'<text x="48" y="{y + 15}" {FONT} font-size="20" font-weight="700" fill="{TX}">{escape(name)}</text>'
             f'<rect x="190" y="{y}" width="380" height="18" rx="9" fill="#fff" fill-opacity=".06"/>'
             f'<rect class="bar" style="animation-delay:{i * .1:.1f}s" x="190" y="{y}" width="{w:.0f}" height="18" rx="9" fill="{col}"/>'
             f'<text x="752" y="{y + 15}" text-anchor="end" {FONT} font-size="19" font-weight="700" letter-spacing="1" fill="{MUT}">{100 * v / total:.1f}%</text>')
open(os.path.join(out, "card-languages.svg"), "w", encoding="utf-8").write(frame("lg", ac2, "Most used languages", "By repository", body))
print(len(own), "repos;", ", ".join(f"{n} {100 * v / total:.0f}%" for n, v in rows))
