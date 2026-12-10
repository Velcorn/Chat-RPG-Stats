"""Raw collection paths and default cutoffs, separate from generated archives."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BETA_END = int(datetime(2026, 10, 28, 18, 15, 54, tzinfo=ZoneInfo("Europe/Berlin")).timestamp())
COLLECTIONS = {"beta": Path("."), "season1": Path("collections/season1")}
# A season's collection starts when the game opens it (`startsAt` of /api/auth/session); runs before are skipped,
# so the first snapshot, and with it the season's start on the page, is the launch itself.
STARTS = {"season1": int(datetime(2026, 12, 9, 16, 0, tzinfo=ZoneInfo("Europe/Berlin")).timestamp())}


def collection_dir(data: Path, season: str) -> Path:
    return data / COLLECTIONS[season]
