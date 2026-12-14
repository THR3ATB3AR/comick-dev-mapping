import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import requests


class ComickScraper:
    BASE_URL = "https://api.comick.dev/v1.0/search/"

    def __init__(self, limit: int = 50, delay: float = 0.35):
        self.limit = limit
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ComickScraper/1.0"
        })

    @staticmethod
    def _backup_existing_file(filepath: Path) -> None:
        """Renames old <name>_last.json before new run."""
        if filepath.exists():
            backup_path = filepath.with_name(f"{filepath.stem}_last{filepath.suffix}")
            filepath.replace(backup_path)
            print(f"[Backup] Old file moved to: {backup_path.name}")

    @staticmethod
    def _init_json_array(filepath: Path) -> None:
        """Creates empty JSON array to start."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with filepath.open("w", encoding="utf-8") as f:
            f.write("[\n]")

    @staticmethod
    def _append_to_json_array(filepath: Path, items: List[Dict[str, Any]], is_first_chunk: bool) -> None:
        """
        Appends a batch of objects to the end of a JSON array without loading the entire file into RAM,
        preserving correct JSON syntax after each write.
        """
        if not items:
            return

        chunk_str = json.dumps(items, ensure_ascii=False, indent=2)
        inner_content = chunk_str[1:-1].strip() 

        with filepath.open("rb+") as f:
            f.seek(0, os.SEEK_END)
            pos = f.tell() - 1
            while pos > 0:
                f.seek(pos)
                if f.read(1) == b"]":
                    break
                pos -= 1

            f.seek(pos)
            prefix = "  " if is_first_chunk else ",\n  "
            payload = f"{prefix}{inner_content}\n]"
            f.write(payload.encode("utf-8"))
            f.truncate()

    def fetch_and_save_by_media_type(
        self,
        media_type: str,
        output_filepath: str | Path,
        on_page_fetched: Optional[Callable[[int, int], None]] = None,
        max_retries: int = 5
    ) -> int:
        """
        Makes backup of old file, fetches pages and appends them to JSON after each request.
        Returns total number of fetched entries.
        """
        filepath = Path(output_filepath)
        self._backup_existing_file(filepath)
        self._init_json_array(filepath)

        total_items = 0
        page = 1

        while True:
            params = {
                "showall": "true",
                "type": "comic",
                "page": page,
                "limit": self.limit,
                "media_type": media_type,
                "t": "false",
            }

            data = None
            fetch_success = False

            for attempt in range(1, max_retries + 1):
                try:
                    response = self.session.get(self.BASE_URL, params=params, timeout=15)

                    if response.status_code == 429:
                        retry_after = int(response.headers.get("Retry-After", 10 * attempt))
                        print(f"[429] Rate limit on page {page}. Waiting {retry_after}s (attempt {attempt}/{max_retries})...")
                        time.sleep(retry_after)
                        continue

                    response.raise_for_status()

                    content_type = response.headers.get("Content-Type", "")
                    if "application/json" not in content_type:
                        raise requests.RequestException(f"Expected JSON, got: {content_type}")

                    data = response.json()
                    fetch_success = True

                    remaining = response.headers.get("x-ratelimit-remaining")
                    if remaining is not None and int(remaining) <= 2:
                        reset_time = int(response.headers.get("x-ratelimit-reset", 5))
                        print(f"[Info] Finishing requests quota ({remaining}). Pausing for {reset_time}s...")
                        time.sleep(reset_time)

                    break

                except requests.RequestException as e:
                    backoff = 2 ** attempt
                    print(
                        f"[Error] Page {page} ('{media_type}') - attempt {attempt}/{max_retries} "
                        f"failed: {e}. Retrying in {backoff}s..."
                    )
                    if attempt < max_retries:
                        time.sleep(backoff)

            if not fetch_success:
                print(f"[Critical] Exceeded {max_retries} attempts on page {page}. Stopping download.")
                break
            if not data or not isinstance(data, list):
                break

            self._append_to_json_array(filepath, data, is_first_chunk=(total_items == 0))
            total_items += len(data)

            if on_page_fetched:
                on_page_fetched(page, total_items)

            if len(data) < self.limit:
                break

            page += 1
            time.sleep(self.delay)

        return total_items