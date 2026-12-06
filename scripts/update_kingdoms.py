"""
Keeps kingdoms.json up to date: which Kingshot kingdoms exist, and when each new one has its first
castle battle (the site opens a kingdom's sign-ups the day after).

Runs once a day from GitHub Actions (.github/workflows/kingdoms.yml), or by hand:
    python scripts/update_kingdoms.py

Source: the public kingdom age tracker on kingshot.net (robots.txt allows these pages; /api/ is not used).
It reads one page a day. Only on the first run (or with --backfill) does it read the timeline pages of the
kingdoms that opened in the last ~2 months, one per second, to learn their first castle battle dates.
"""

import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

SITE = "https://kingshot.net"
OUT = Path(__file__).resolve().parent.parent / "kingdoms.json"
UA = "kingshot-planner-kingdom-list/1.0 (once a day)"
CASTLE_DAY = 54          # the first castle battle is on day 54 (the open day is day 1)
KEEP_DAYS = 120          # forget kingdoms whose first castle battle is this long past (they're simply "open")


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def castle_from_open(opened: str) -> str:
    return (dt.date.fromisoformat(opened) + dt.timedelta(days=CASTLE_DAY - 1)).isoformat()


def read_tracker() -> dict[int, str]:
    """kingdom number -> open date (YYYY-MM-DD) for the recently opened kingdoms on the tracker."""
    html = get(f"{SITE}/kingdom-age-tracker")
    start = html.find('id="age-directory"')
    if start < 0:
        raise RuntimeError("tracker page layout changed: no age-directory section")
    found: dict[int, str] = {}
    for group in html[start:].split('<time dateTime="')[1:]:
        date = group[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            continue
        for k in re.findall(r'href="/kingdom-timeline/(\d+)"', group):
            found.setdefault(int(k), date)
    if not found:
        raise RuntimeError("tracker page layout changed: no kingdoms found")
    return found


def read_timeline(k: int) -> tuple[str | None, str | None]:
    """(open date, first castle battle date) from one kingdom's timeline page."""
    html = get(f"{SITE}/kingdom-timeline/{k}")
    times = re.findall(r'<time dateTime="(\d{4}-\d{2}-\d{2})"', html)
    opened = times[0] if times else None
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})<!-- --> Â· <!-- -->First Castle Battle", html)
    castle = f"{m.group(3)}-{m.group(1)}-{m.group(2)}" if m else None
    return opened, castle


def main() -> int:
    today = dt.datetime.now(dt.timezone.utc).date()
    data = json.loads(OUT.read_text("utf-8")) if OUT.exists() else {}
    kingdoms: dict[str, dict] = data.get("kingdoms", {})
    backfill = "--backfill" in sys.argv or not data.get("backfilled")

    tracker = read_tracker()
    for k, opened in tracker.items():
        e = kingdoms.setdefault(str(k), {})
        e["opened"] = opened
        e.setdefault("castle", castle_from_open(opened))
    newest = max([data.get("maxKingdom", 0), *tracker])

    if backfill:
        # walk down from the oldest kingdom on the tracker until kingdoms are past their first castle battle
        k, misses = min(tracker) - 1, 0
        last_castle = kingdoms[str(min(tracker))]["castle"]
        while k > 0 and misses < 5:
            time.sleep(1)
            try:
                opened, castle = read_timeline(k)
            except Exception as err:  # keep going; a missing page gets the next kingdom's (later) date
                print(f"K{k}: {err}", file=sys.stderr)
                opened, castle = None, None
            if not opened and not castle:
                misses += 1
                castle = last_castle
            else:
                misses = 0
            castle = castle or castle_from_open(opened)
            last_castle = castle
            kingdoms[str(k)] = {**({"opened": opened} if opened else {}), "castle": castle}
            if dt.date.fromisoformat(castle) < today - dt.timedelta(days=7):
                break
            k -= 1
        data["backfilled"] = today.isoformat()

    # drop kingdoms long past their first castle battle: anything not listed is open
    cutoff = today - dt.timedelta(days=KEEP_DAYS)
    kingdoms = {k: v for k, v in kingdoms.items() if dt.date.fromisoformat(v["castle"]) >= cutoff}

    out = {
        "source": "kingshot.net kingdom age tracker",
        "castleDay": CASTLE_DAY,
        "note": "A kingdom's sign-ups open the day after its first castle battle. Kingdoms not listed here are past it.",
        "maxKingdom": newest,
        "backfilled": data.get("backfilled"),
        "kingdoms": dict(sorted(kingdoms.items(), key=lambda kv: -int(kv[0]))),
    }
    old = OUT.read_text("utf-8") if OUT.exists() else ""
    new = json.dumps(out, indent=1) + "\n"
    if new != old:
        OUT.write_text(new, "utf-8")
        print(f"kingdoms.json updated: newest K{newest}, {len(kingdoms)} recent kingdoms")
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
