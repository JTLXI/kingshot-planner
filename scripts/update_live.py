"""
Downloads where every player's city is in a kingdom, so the map can show the real server and block the tiles
they sit on. Data: the MightPulse API (https://api.mightpulse.com, player positions only; no banners or HQs).

Runs every 6 hours from GitHub Actions (.github/workflows/live.yml); each kingdom is refreshed about once a day. The API key lives only in the
repository secret MIGHTPULSE_API_KEY; it is never put in the website. By hand:
    set MIGHTPULSE_API_KEY=kss_...   then   python scripts/update_live.py 1630

Which kingdoms: the numbers given on the command line or in LIVE_KINGDOMS, plus every kingdom set up on the site.
Writes live/{kingdom}.json  ->  {"kid", "updated", "source", "players": [[x, y, name, tag, power, tc], ...]}
x, y are in-game coordinates of the city's corner (the city covers x..x+1, y..y+1).
"""

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.mightpulse.com/v1"
FIRESTORE = "https://firestore.googleapis.com/v1/projects/kingshot-planner-7272e/databases/(default)/documents/kingdoms"
FIREBASE_WEB_KEY = "AIzaSyC6BzVSu65GgUjMCnjcWaBa5DuHzg7ZKj0"  # the site's public web key (also in firebase-config.js)
OUT = Path(__file__).resolve().parent.parent / "live"
UA = "kingshot-planner-live-map/1.0"
STORED_OK = 6 * 3600     # stored data up to 6 hours old is fine: don't make MightPulse refresh players for us
RESERVE = 300            # leave this many of the day's requests unused
MAX_ALLIANCES = 40
REFRESH_HOURS = 20       # a kingdom costs ~1 request per player, so each one is refreshed about once a day


class OutOfRequests(Exception):
    pass


class Api:
    def __init__(self, key: str):
        self.key = key
        self.day_left = None

    def get(self, path: str, params: dict | None = None):
        url = f"{API}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
        for attempt in range(4):
            if self.day_left is not None and self.day_left < RESERVE:
                raise OutOfRequests(f"only {self.day_left} requests left today")
            time.sleep(1.1)  # stay under 60 a minute
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.key}", "User-Agent": UA,
                                                       "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    left = r.headers.get("X-RateLimit-Remaining-Day")
                    if left is not None and left.isdigit():
                        self.day_left = int(left)
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                if err.code == 404:
                    return None
                if err.code == 429:
                    wait = int(err.headers.get("Retry-After") or 60)
                    if wait > 600:
                        raise OutOfRequests("daily limit reached")
                    time.sleep(wait + 1)
                    continue
                if err.code >= 500 and attempt < 3:
                    time.sleep(5)
                    continue
                raise
            except (urllib.error.URLError, TimeoutError):
                if attempt < 3:
                    time.sleep(5)
                    continue
                raise
        raise RuntimeError(f"gave up on {path}")


def dicts(node):
    """Every dict anywhere inside a JSON value."""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from dicts(v)
    elif isinstance(node, list):
        for v in node:
            yield from dicts(v)


def site_kingdoms() -> list[str]:
    """Kingdoms set up on the site (public list in Firestore)."""
    out, token = [], None
    try:
        while True:
            q = {"key": FIREBASE_WEB_KEY, "pageSize": 300, "mask.fieldPaths": "createdAt"}
            if token:
                q["pageToken"] = token
            req = urllib.request.Request(f"{FIRESTORE}?{urllib.parse.urlencode(q)}", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            out += [d["name"].rsplit("/", 1)[-1] for d in data.get("documents", [])]
            token = data.get("nextPageToken")
            if not token:
                break
    except Exception as err:  # the site's list is a bonus; the fixed list still works
        print(f"couldn't read the site's kingdoms: {err}", file=sys.stderr)
    return [k for k in out if k.isdigit()]


def players_of(api: Api, kid: str) -> list[list]:
    """[x, y, name, tag, power, town center] for the players of one kingdom."""
    ids: dict[str, str] = {}  # governor_id -> alliance tag
    board = api.get(f"/kingdoms/{kid}/ranks", {"board": "alliance_power", "limit": 100}) or {}
    tags = []
    for d in dicts(board):
        tag = d.get("abbr")
        if isinstance(tag, str) and tag and tag not in tags:
            tags.append(tag)
    for tag in tags[:MAX_ALLIANCES]:
        al = api.get(f"/alliances/{kid}/{urllib.parse.quote(tag, safe='')}", {"include": "info,roster", "max_age": 604800})
        for m in dicts(al or {}):
            gid = m.get("governor_id")
            if gid and "nick_name" in m:
                ids.setdefault(str(gid), tag)
    # strong players outside the big alliances
    top = api.get(f"/kingdoms/{kid}/ranks", {"board": "personal_power", "limit": 100}) or {}
    for d in dicts(top):
        gid = d.get("governor_id")
        if gid and "nick_name" in d:
            ids.setdefault(str(gid), d.get("alliance_abbr") or "")

    found: dict[str, list] = {}
    gids = list(ids)
    for i in range(0, len(gids), 50):
        res = api.get("/players", {"ids": ",".join(gids[i:i + 50]), "include": "base", "max_age": STORED_OK})
        for p in dicts(res or {}):
            x, y, gid = p.get("x"), p.get("y"), p.get("governor_id") or p.get("fid")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)) or gid is None:
                continue
            if str(p.get("kid", kid)) != kid or not (0 < x < 1199 and 0 < y < 1199):
                continue  # moved to another kingdom, or not on the map
            al = p.get("alliance") or {}
            tag = (al.get("abbr") if isinstance(al, dict) else None) or ids.get(str(gid), "")
            found[str(gid)] = [int(x), int(y), str(p.get("nick_name") or "")[:30], tag or "",
                               int(p.get("power") or 0), int(p.get("town_center_level") or 0)]
    return sorted(found.values(), key=lambda r: -r[4])


def main() -> int:
    key = os.environ.get("MIGHTPULSE_API_KEY", "").strip()
    if not key:
        print("No MIGHTPULSE_API_KEY secret yet: nothing to do.")
        return 0
    wanted = [a for a in sys.argv[1:] if a.isdigit()]
    wanted += [k.strip() for k in os.environ.get("LIVE_KINGDOMS", "").split(",") if k.strip().isdigit()]
    if not wanted or "--site" in sys.argv or os.environ.get("LIVE_INCLUDE_SITE", "1") == "1":
        wanted += site_kingdoms()
    kingdoms = list(dict.fromkeys(wanted))
    OUT.mkdir(exist_ok=True)

    # oldest first, so with a small daily allowance every kingdom still gets its turn
    def age(k):
        f = OUT / f"{k}.json"
        try:
            return json.loads(f.read_text("utf-8")).get("updated", "")
        except Exception:
            return ""
    kingdoms.sort(key=age)
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=REFRESH_HOURS)).isoformat()
    kingdoms = [k for k in kingdoms if age(k) < cutoff or k in sys.argv[1:]]
    if not kingdoms:
        print("every kingdom was refreshed in the last day")
        return 0

    api = Api(key)
    done = 0
    for kid in kingdoms:
        try:
            players = players_of(api, kid)
        except OutOfRequests as err:
            print(f"stopping: {err}")
            break
        except Exception as err:
            print(f"K{kid}: {err}", file=sys.stderr)
            continue
        if not players:
            print(f"K{kid}: no player positions")
            continue
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
        data = {"kid": int(kid), "updated": now, "source": "MightPulse (mightpulse.com)", "players": players}
        (OUT / f"{kid}.json").write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n", "utf-8")
        print(f"K{kid}: {len(players)} cities")
        done += 1
    print(f"updated {done} of {len(kingdoms)} kingdoms; requests left today: {api.day_left}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
