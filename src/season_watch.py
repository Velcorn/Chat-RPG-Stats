"""Watch three public endpoints for the launch of Season 1."""
import argparse
import json
import urllib.error
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from collect import Site

ENDPOINTS = {
    "leaderboard": "/api/leaderboard",
    "rules": "/api/rules",
    "combat_history": "/api/combat/history",
}


def key_paths(value, prefix: str = "") -> set[str]:
    paths = set()
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else key
            paths.add(path)
            paths.update(key_paths(child, path))
    elif isinstance(value, list):
        for child in value:
            paths.update(key_paths(child, f"{prefix}[]"))
    return paths


def fingerprint(responses: dict) -> dict:
    board, rules, fights = (responses[name] for name in ENDPOINTS)
    players = board if isinstance(board, list) else []
    return {
        "leaderboard": {
            "keys": sorted(key_paths(board)),
            "entries": len(players),
            "progressed": sum(
                (player.get("level") or 0) > 1 or (player.get("gearScore") or 0) > 0
                for player in players if isinstance(player, dict)
            ),
        },
        "rules": {"keys": sorted(rules) if isinstance(rules, dict) else []},
        "combat_history": {
            "keys": sorted(key_paths(fights)),
            "entries": len(fights) if isinstance(fights, list) else 0,
        },
    }


def launched(previous: dict | None, current: dict) -> bool:
    return bool(
        current["leaderboard"]["progressed"]
        or current["combat_history"]["entries"]
        or (previous is not None and any(previous[name]["keys"] != current[name]["keys"]
                                        for name in ("leaderboard", "rules")))
    )


def report(previous: dict | None, current: dict) -> str:
    board, fights = current["leaderboard"], current["combat_history"]
    lines = [
        f"- Rangliste: {board['progressed']} von {board['entries']} Einträgen mit Level > 1 oder Ausrüstungswert > 0.",
        f"- Kampfarchiv: {fights['entries']} Einträge.",
    ]
    if previous is not None:
        for name, endpoint in ENDPOINTS.items():
            before, after = set(previous[name]["keys"]), set(current[name]["keys"])
            for label, keys in (("neu", after - before), ("entfernt", before - after)):
                if keys:
                    shown = ", ".join(sorted(keys)[:12])
                    extra = f" (+{len(keys) - 12} weitere)" if len(keys) > 12 else ""
                    lines.append(f"- `{endpoint}` ({label}): `{shown}`{extra}")
    return "\n".join(lines) + "\n"


def save_samples(directory: Path, responses: dict[str, bytes]) -> None:
    samples = directory / "season1_samples"
    if samples.exists():
        return
    with TemporaryDirectory(dir=directory) as temp:
        batch = Path(temp) / samples.name
        batch.mkdir()
        for name, raw in responses.items():
            (batch / f"{name}.json").write_bytes(raw)
        batch.rename(samples)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    baseline = Path("watch/season_watch.json")
    previous = json.loads(baseline.read_text("utf-8")) if baseline.exists() else None
    if previous is not None and "launched" in previous:
        print("Startsignal für Season 1 bereits gespeichert.")
        return 0

    site = Site()
    try:
        raw = {name: site.fetch(endpoint, "application/json") for name, endpoint in ENDPOINTS.items()}
        current = fingerprint({name: json.loads(body) for name, body in raw.items()})
    except urllib.error.HTTPError as exc:
        exc.close()
        return 0
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0

    signal = launched(previous, current)
    if previous is None or signal:
        baseline.parent.mkdir(exist_ok=True)
        if signal:
            save_samples(baseline.parent, raw)
            if args.report is not None:
                args.report.write_text(report(previous, current), "utf-8")
            current["launched"] = datetime.now(UTC).isoformat()
        pending = baseline.with_suffix(".tmp")
        pending.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", "utf-8")
        pending.replace(baseline)
    print("Startsignal für Season 1 erkannt." if signal else "Kein Startsignal für Season 1.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
