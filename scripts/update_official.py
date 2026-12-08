"""Publish only data returned by the official Narou APIs; never collect HTML."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode
import urllib.request

JST = timezone(timedelta(hours=9))
API = "https://api.syosetu.com"
ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "official-stats.json"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get_json(path, params):
    request = urllib.request.Request(API + path + "?" + urlencode(params), headers={
        "User-Agent": "novel-official-stats/1.0 (+https://github.com/helloyimi77/novel)",
        "Accept": "application/json",
    })
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=25) as resp:
        return json.load(resp)


def nonnegative(row, key):
    value = row[key]
    if type(value) is not int or value < 0:
        raise ValueError(f"Unexpected {key} from API")
    return value


def collect(books, now, fetch=get_json, pause=time.sleep):
    today = now.date()
    active = [b for b in books if not b.get("prerelease") or
              (b.get("releaseDate") and b["releaseDate"] <= today.isoformat())]
    codes = [b["ncode"].lower() for b in active]
    if not codes or len(set(codes)) != len(codes) or any(not re.fullmatch(r"n[0-9]+[a-z]+", c) for c in codes):
        raise ValueError("Invalid or duplicate work codes")
    raw = fetch("/novelapi/api/", {"out": "json", "lim": len(codes), "ncode": "-".join(codes),
                                  "of": "n-gp-wp-f", "opt": "weekly"})
    if not isinstance(raw, list) or not raw or raw[0].get("allcount") != len(codes):
        raise ValueError("Work count differs from config; existing snapshot is unchanged")
    reports = {r["ncode"].lower(): r for r in raw[1:]}
    if len(raw[1:]) != len(codes) or set(reports) != set(codes):
        raise ValueError("Work list differs from config; existing snapshot is unchanged")
    # Avoid today's potentially incomplete daily/weekly/monthly export.
    latest = today - timedelta(days=1)
    dates = {"daily": (latest, "d"),
             "weekly": (latest - timedelta(days=(latest.weekday() - 1) % 7), "w"),
             "monthly": (latest.replace(day=1), "m")}
    ranks = {}
    for key, (day, kind) in dates.items():
        pause(3)
        rows = fetch("/rank/rankget/", {"out": "json", "rtype": day.strftime("%Y%m%d") + "-" + kind})
        if (not isinstance(rows, list) or len(rows) != 300 or
                sorted(nonnegative(row, "rank") for row in rows) != list(range(1, 301))):
            raise ValueError(f"Missing or incomplete {key} ranking; existing snapshot is unchanged")
        ranks[key] = {r["ncode"].lower(): r["rank"] for r in rows if r["ncode"].lower() in reports}
    return {
        "updated_at": now.isoformat(timespec="seconds"),
        "ranking_dates": {key: day.isoformat() for key, (day, _) in dates.items()},
        "works": [{
            "ncode": code, "title": book.get("shortTitle") or book["title"],
            **{key: nonnegative(reports[code], key) for key in
               ("weekly_unique", "global_point", "weekly_point", "fav_novel_cnt")},
            "ranks": {key: values.get(code) for key, values in ranks.items()},
        } for book, code in zip(active, codes)],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Perform live check without writing")
    args = parser.parse_args()
    books = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))["books"]
    data = collect(books, datetime.now(JST))
    if not args.check:
        pending = DEST.with_suffix(".tmp")
        pending.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        pending.replace(DEST)
    print(f"Verified {len(data['works'])} works and three official top-300 lists.")


if __name__ == "__main__":
    main()
