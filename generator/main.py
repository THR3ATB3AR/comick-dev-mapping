import time
from pathlib import Path
from comick_scraper import ComickScraper
from misc import save_json_counts
from mapper import process_comick_raw
import requests


def progress_callback(media_type: str):
    def _callback(page: int, total_items: int):
        print(f"  [{media_type.upper()}] Page {page} saved | Total items: {total_items}")
    return _callback


def run_comick_sync():
    fetcher = ComickScraper(limit=50, delay=0.35)
    out_dir = Path("database/raw")
    durations: dict[str, float] = {}

    for media in [
        "anime", 
        "manga"]:
        print(f"Starting download for {media}...")
        file_path = out_dir / f"comick_{media}_raw.json"

        start_time = time.perf_counter()
        total = fetcher.fetch_and_save_by_media_type(
            media_type=media,
            output_filepath=file_path,
            on_page_fetched=progress_callback(media)
        )
        elapsed = time.perf_counter() - start_time
        durations[file_path.name] = elapsed

        print(f"Finished '{media}' in {elapsed:.2f}s. Saved {total} entries to: {file_path}")

    stats = save_json_counts(data_dir=out_dir, output_file="counts.json", durations=durations)
    print("\nSummary:", stats)


def download_animeapi_mapping(output_path: str | Path) -> Path:
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    response = requests.get("https://raw.githubusercontent.com/nattadasu/animeApi/refs/heads/v3/database/animeapi.json", timeout=15)
    response.raise_for_status()
    dest.write_bytes(response.content)
    return dest

if __name__ == "__main__":
    run_comick_sync()
    
    download_animeapi_mapping("database/raw/animeapi.json")

    process_comick_raw(
        raw_filepath="database/raw/comick_anime_raw.json",
        output_dir="database",
        prefix="comick_anime",
        animeapi_filepath="database/raw/animeapi.json",
        pretty=False 
    )

    process_comick_raw(
        raw_filepath="database/raw/comick_manga_raw.json",
        output_dir="database",
        prefix="comick_manga",
        pretty=False
    )
