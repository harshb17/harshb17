#!/usr/bin/env python3
"""Generate the CORE DIAGNOSTICS live panel SVGs (dark + light variants).

Reads real stats for the GitHub user:
  - contributions in the trailing 12 months (GraphQL contributionsCollection)
  - private contributions within that period (restrictedContributionsCount,
    populated when the token belongs to the account owner)
  - public repos (REST)
  - current streak (computed from the contribution calendar)

Renders two self-contained animated SVGs:
  dist/core-diagnostics-dark.svg
  dist/core-diagnostics-light.svg

Environment:
  GITHUB_USER   login to read (default: harshb17)
  GITHUB_TOKEN  token for the API. When this is the account owner's PAT
                (repo scope), private contributions are included in the
                totals. The repo-scoped Actions token sees public only.
  OUT_DIR       output directory (default: dist)
  SELFTEST      set to 1 to render with sample data, no network calls
"""

import datetime
import json
import os
import sys
import urllib.request

USER = os.environ.get("GITHUB_USER", "harshb17")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.environ.get("OUT_DIR", "dist")
SELFTEST = os.environ.get("SELFTEST", "") == "1"

API = "https://api.github.com"
UA = {"User-Agent": "core-diagnostics-generator"}


def fetch_json(url, payload=None, token=None):
    headers = dict(UA)
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode())


def collect_stats():
    """Return (commits_12m, private_12m, public_repos, streak_days, timestamp)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    ts = now.strftime("%Y-%m-%d %H:%M")

    if SELFTEST:
        return 268, 32, 12, 7, ts

    repos = fetch_json(f"{API}/users/{USER}")["public_repos"]

    query = (
        "query($u:String!,$f:DateTime!,$t:DateTime!){"
        "user(login:$u){contributionsCollection(from:$f,to:$t){"
        "restrictedContributionsCount "
        "contributionCalendar{totalContributions weeks{contributionDays{"
        "date contributionCount}}}}}}"
    )
    frm = now - datetime.timedelta(days=365)
    data = fetch_json(
        f"{API}/graphql",
        payload={
            "query": query,
            "variables": {"u": USER, "f": frm.isoformat(), "t": now.isoformat()},
        },
        token=TOKEN,
    )
    coll = data["data"]["user"]["contributionsCollection"]
    private = coll["restrictedContributionsCount"]
    cal = coll["contributionCalendar"]
    commits = cal["totalContributions"]

    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    streak = 0
    i = len(days) - 1
    if days[i]["contributionCount"] == 0:
        i -= 1
    while i >= 0 and days[i]["contributionCount"] > 0:
        streak += 1
        i -= 1

    return commits, private, repos, streak, ts


PALETTES = {
    "dark": {
        "__F1__": "#263746",
        "__F2__": "#8193A5",
        "__GRID__": "#6CB6FF",
        "__GRIDO__": ".05",
        "__SCAN__": "#6CB6FF",
        "__FACE__": "#0D1117",
        "__MODBG__": "#161B22",
        "__MODST__": "#657786",
        "__TITLE__": "#DCEAF5",
        "__LBL__": "#A9B7C6",
        "__CMD__": "#A9B7C6",
        "__DOT__": "#657786",
        "__OK__": "#6CB6FF",
        "__NUM__": "#DCEAF5",
        "__ACC__": "#4C9BE8",
        "__SMALL__": "#657786",
        "__TRACK__": "#202A35",
    },
    "light": {
        "__F1__": "#DCE3EA",
        "__F2__": "#A9B7C6",
        "__GRID__": "#367DBB",
        "__GRIDO__": ".06",
        "__SCAN__": "#2463A5",
        "__FACE__": "#FFFFFF",
        "__MODBG__": "#F6F8FA",
        "__MODST__": "#A9B7C6",
        "__TITLE__": "#202A35",
        "__LBL__": "#657786",
        "__CMD__": "#202A35",
        "__DOT__": "#657786",
        "__OK__": "#2463A5",
        "__NUM__": "#202A35",
        "__ACC__": "#4C9BE8",
        "__SMALL__": "#657786",
        "__TRACK__": "#DCE3EA",
    },
}

TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 340" font-family="monospace">
<defs>
<linearGradient id="frame" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="__F1__"/>
<stop offset=".5" stop-color="__F2__"/>
<stop offset="1" stop-color="__F1__"/>
</linearGradient>
<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
<path d="M32 0H0V32" fill="none" stroke="__GRID__" stroke-opacity="__GRIDO__"/>
</pattern>
<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="__SCAN__" stop-opacity="0"/>
<stop offset=".5" stop-color="__SCAN__" stop-opacity=".14"/>
<stop offset="1" stop-color="__SCAN__" stop-opacity="0"/>
</linearGradient>
</defs>
<style>
@keyframes reveal{from{opacity:0}to{opacity:1}}
@keyframes gfill{to{transform:scaleX(1)}}
@keyframes led{0%,100%{opacity:1}50%{opacity:.15}}
@keyframes cur{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes scan{from{transform:translateX(0)}to{transform:translateX(960px)}}
.lg{opacity:0;animation:reveal .4s ease-out forwards}
.led{animation:led 1.6s ease-in-out infinite}
.cur{animation:cur 1.1s infinite}
.gbar{transform:scaleX(0);animation:gfill .9s ease-out forwards}
.scanner{animation:scan 6s linear infinite}
</style>
<rect width="880" height="340" rx="14" fill="url(#frame)" stroke="#657786" stroke-width="2"/>
<rect x="10" y="10" width="860" height="320" rx="10" fill="__FACE__" stroke="#657786" stroke-opacity=".6"/>
<rect x="10" y="10" width="860" height="320" rx="10" fill="url(#grid)"/>
<text x="30" y="44" font-size="16" font-weight="bold" letter-spacing="2" fill="__TITLE__">CORE DIAGNOSTICS // TITANIUM-01</text>
<circle class="led" cx="640" cy="38" r="6" fill="__ACC__"/>
<text x="654" y="42" font-size="11" letter-spacing="1" fill="__LBL__">SYS_STATUS: ONLINE</text>
<line x1="30" y1="58" x2="850" y2="58" stroke="__MODST__" stroke-opacity=".6"/>

<rect x="18" y="64" width="440" height="246" rx="8" fill="__MODBG__" stroke="__MODST__" stroke-opacity=".5"/>
<text x="30" y="84" font-size="11" letter-spacing="2" fill="__LBL__">BOOT_SEQUENCE</text>

<text class="lg" style="animation-delay:.2s" x="30" y="108" font-size="13" fill="__CMD__">&gt; POWER_ON SELF_TEST <tspan fill="__DOT__">..................</tspan> <tspan fill="__OK__">OK</tspan></text>
<text class="lg" style="animation-delay:.6s" x="30" y="134" font-size="13" fill="__CMD__">&gt; INITIALIZING CORE_01 <tspan fill="__DOT__">................</tspan> <tspan fill="__OK__">OK</tspan></text>
<text class="lg" style="animation-delay:1s" x="30" y="160" font-size="13" fill="__CMD__">&gt; LOADING AI_MODULE <tspan fill="__DOT__">...................</tspan> <tspan fill="__OK__">OK</tspan></text>
<text class="lg" style="animation-delay:1.4s" x="30" y="186" font-size="13" fill="__CMD__">&gt; CALIBRATING DATA_FLOW <tspan fill="__DOT__">...............</tspan> <tspan fill="__OK__">OK</tspan></text>
<text class="lg" style="animation-delay:1.8s" x="30" y="212" font-size="13" fill="__CMD__">&gt; SYNCING GITHUB TELEMETRY <tspan fill="__DOT__">...........</tspan> <tspan fill="__OK__">OK</tspan></text>
<text class="lg" style="animation-delay:2.4s" x="30" y="238" font-size="13" fill="__CMD__">&gt; COMMITS: <tspan fill="__NUM__" font-weight="bold">__COMMITS__</tspan>  PRIVATE: <tspan fill="__NUM__" font-weight="bold">__PRIVATE__</tspan>  REPOS: <tspan fill="__NUM__" font-weight="bold">__REPOS__</tspan>  STREAK: <tspan fill="__NUM__" font-weight="bold">__STREAK__D</tspan></text>
<text class="lg" style="animation-delay:3s" x="30" y="264" font-size="13" font-weight="bold" fill="__OK__">&gt; ALL SYSTEMS OPERATIONAL</text>
<rect class="cur" x="232" y="252" width="9" height="15" fill="__OK__"/>

<rect x="490" y="76" width="360" height="70" rx="8" fill="__MODBG__" stroke="__MODST__" stroke-opacity=".5"/>
<text x="506" y="98" font-size="11" letter-spacing="1" fill="__LBL__">COMMITS / 12M · PUBLIC + PRIVATE</text>
<text x="834" y="104" text-anchor="end" font-size="26" font-weight="bold" fill="__NUM__">__COMMITS__</text>
<rect x="506" y="124" width="328" height="8" rx="4" fill="__TRACK__"/>
<rect class="gbar" style="animation-delay:2.6s;transform-origin:506px 124px" x="506" y="124" width="__G1__" height="8" rx="4" fill="__ACC__"/>

<rect x="490" y="158" width="360" height="70" rx="8" fill="__MODBG__" stroke="__MODST__" stroke-opacity=".5"/>
<text x="506" y="180" font-size="11" letter-spacing="1" fill="__LBL__">PUBLIC REPOS</text>
<text x="834" y="186" text-anchor="end" font-size="26" font-weight="bold" fill="__NUM__">__REPOS__</text>
<rect x="506" y="206" width="328" height="8" rx="4" fill="__TRACK__"/>
<rect class="gbar" style="animation-delay:2.8s;transform-origin:506px 206px" x="506" y="206" width="__G2__" height="8" rx="4" fill="__ACC__"/>

<rect x="490" y="240" width="360" height="70" rx="8" fill="__MODBG__" stroke="__MODST__" stroke-opacity=".5"/>
<text x="506" y="262" font-size="11" letter-spacing="1" fill="__LBL__">CURRENT STREAK / DAYS</text>
<text x="834" y="268" text-anchor="end" font-size="26" font-weight="bold" fill="__NUM__">__STREAK__</text>
<rect x="506" y="288" width="328" height="8" rx="4" fill="__TRACK__"/>
<rect class="gbar" style="animation-delay:3s;transform-origin:506px 288px" x="506" y="288" width="__G3__" height="8" rx="4" fill="__ACC__"/>

<text x="30" y="323" font-size="10" letter-spacing="1" fill="__SMALL__">LAST BOOT: __TS__ UTC · AUTO-GENERATED VIA GITHUB ACTIONS</text>
<text x="850" y="323" text-anchor="end" font-size="10" letter-spacing="1" fill="__SMALL__">REV 2.6 · TITANIUM CORE</text>

<rect class="scanner" x="-80" y="10" width="80" height="320" fill="url(#scan)"/>
</svg>
"""


def render(palette, commits, private, repos, streak, ts):
    g1 = int(round(min(commits / 500.0, 1.0) * 328))
    g2 = int(round(min(repos / 30.0, 1.0) * 328))
    g3 = int(round(min(streak / 60.0, 1.0) * 328))
    tokens = dict(palette)
    tokens.update(
        {
            "__COMMITS__": str(commits),
            "__PRIVATE__": str(private),
            "__REPOS__": str(repos),
            "__STREAK__": str(streak),
            "__TS__": ts,
            "__G1__": str(g1),
            "__G2__": str(g2),
            "__G3__": str(g3),
        }
    )
    svg = TEMPLATE
    for key, value in tokens.items():
        svg = svg.replace(key, value)
    return svg


def main():
    commits, private, repos, streak, ts = collect_stats()
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, palette in PALETTES.items():
        path = os.path.join(OUT_DIR, f"core-diagnostics-{name}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render(palette, commits, private, repos, streak, ts))
        print(f"wrote {path}")
    print(f"stats: commits_12m={commits} private={private} repos={repos} streak={streak}d")


if __name__ == "__main__":
    sys.exit(main())
