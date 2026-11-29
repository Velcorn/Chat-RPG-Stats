"""Raw collection paths and default cutoffs, separate from generated archives."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BETA_END = int(datetime(2026, 10, 28, 18, 15, 54, tzinfo=ZoneInfo("Europe/Berlin")).timestamp())
COLLECTIONS = {"beta": Path("."), "season1": Path("collections/season1")}


def collection_dir(data: Path, season: str) -> Path:
    return data / COLLECTIONS[season]
