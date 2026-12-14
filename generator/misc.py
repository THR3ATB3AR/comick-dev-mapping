import json
from pathlib import Path
from typing import Dict, Optional


def _format_duration(seconds: float) -> str:
    """Zamienia sekundy na czytelny format HH:MM:SS."""
    total_sec = int(round(seconds))
    hours, remainder = divmod(total_sec, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def save_json_counts(
    data_dir: str | Path = "database/raw",
    output_file: str = "counts.json",
    durations: Optional[Dict[str, float]] = None
) -> dict:
    folder = Path(data_dir)
    out_path = folder / output_file
    durations = durations or {}
    stats = {}

    for f in sorted(folder.glob("*.json")):
        if f.name == output_file:
            continue

        with f.open("r", encoding="utf-8") as file:
            data = json.load(file)
            count = len(data) if isinstance(data, (list, dict)) else 0

        entry = {"count": count}
        if f.name in durations:
            sec = round(durations[f.name], 2)
            entry["duration_seconds"] = sec
            entry["duration_formatted"] = _format_duration(sec)

        stats[f.name] = entry

    if durations:
        total_sec = round(sum(durations.values()), 2)
        stats["_total_scrape_time"] = {
            "duration_seconds": total_sec,
            "duration_formatted": _format_duration(total_sec)
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    return stats