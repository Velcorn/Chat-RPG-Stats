"""One-off catch-up: pay spread (`pg`) and loot counts (`lt`), class and spec totals (`cx`),
or mead rounds (`met`).

The game keeps a fight's report for a week. This reads those reports again, a request every PAUSE seconds like a
normal run, and writes the digests into a day file of its own (`<day>-backfill.jsonl`, a record that only carries
`fightx`; `build.History` merges it and does not count it as a run). Counts and spreads only, nothing per player."""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
from datetime import datetime
from pathlib import Path

import build
import collect
import fightstats
from seasons import COLLECTIONS, collection_dir

KEPT = 6.5 * 86400  # a bit under the game's week, so a report is not deleted while it is read


def missing(h: build.History, now: float, cx: bool = False, met: bool = False) -> list[dict]:
    """Recent fights missing the requested digest, oldest first. Only --met includes raids."""
    out = []
    for f in h.fights:
        t = fightstats.iso_ts(f.get("endedAt"))
        if (not met and f.get("kind") == "RAID") or t is None or t < now - KEPT:
            continue
        digest = h.fightx.get(f["id"], {})
        if cx:
            rows = (digest.get("cx") or {}).values()
            needs_report = not rows or any(len(row) < 8 for row in rows)
        elif met:
            needs_report = "met" not in digest
        else:
            needs_report = "lt" not in digest
        if needs_report:
            out.append(f)
    return sorted(out, key=lambda f: f["id"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--season", choices=COLLECTIONS, default="beta")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--met", action="store_true", help="Met-Runden")
    mode.add_argument("--cx", action="store_true", help="fill in specialization totals")
    ap.add_argument("--limit", type=int, default=150, help="most reports to read")
    ap.add_argument("--dry", action="store_true", help="only count what is missing")
    args = ap.parse_args()
    now = time.time()
    data = collection_dir(args.data, args.season)
    todo = missing(build.History(build.replay(data / "days")), now, cx=args.cx, met=args.met)[:args.limit]
    what = "Kampfwerte je Spezialisierung" if args.cx else "Beute- und Silberverteilung"
    if args.met:
        what = "Met-Runden"
    print(f"{len(todo)} Kämpfe ohne {what}")
    if args.dry or not todo:
        return 0
    site, got = collect.Site(), {}
    details = json.loads((data / "state.json").read_text("utf-8")).get("details", {}) if args.cx else {}
    for f in todo:
        try:
            report = site.get(f"/api/combat/history/{f['id']}")
        except urllib.error.HTTPError as exc:
            print(f"Kampf {f['id']}: {exc.code}, übersprungen")
            continue
        if args.met:
            if (met := collect.mead_count(report.get("log"))) is not None:
                got[str(f["id"])] = {"met": met}
        elif args.cx:
            if cx := collect.class_digest(report, details):
                got[str(f["id"])] = {"cx": cx}
        else:
            digest = collect.detail_digest(report)
            got[str(f["id"])] = {k: digest[k] for k in ("pg", "lt")}
    path = data / "days" / f"{datetime.fromtimestamp(now):%Y-%m-%d}-backfill.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"t": int(now), "part": "backfill", "req": site.requests, "fightx": got},
                            ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(got)} Kämpfe nachgetragen, {site.requests} Anfragen -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
