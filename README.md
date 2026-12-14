# comick-dev-mapping

Automated ID mapping and metadata database for **Comick** (`anime` and `manga`), cross-referenced with external trackers and enriched with [animeApi](https://github.com/nattadasu/animeApi).

## Overview

This repository provides regularly updated JSON datasets mapping Comick entries to external database identifiers, along with extracted metadata (such as cover URLs).

- **Media types:** `anime` and `manga`
- **External IDs:** `anilist`, `myanimelist`, `mangabaka`, `mangaupdates`
- **Enrichment:** Missing anime external IDs are filled using `nattadasu/animeApi` (`v3/database/animeapi.json`) via O(1) index lookups on `anilist`, `myanimelist`, and `animeplanet` slugs.
- **Automated updates:** A GitHub Actions workflow runs weekly to re-scrape, re-map, and commit updated files.

## Repository Structure

```text
.
├── .github/workflows/
│   └── update-mappings.yml        # Weekly scheduled sync & commit workflow
├── database/
│   ├── comick_anime_comick_ids.json
│   ├── comick_anime_comick_filled_ids.json
│   ├── comick_anime_comick_meta.json
│   ├── comick_manga_comick_ids.json
│   ├── comick_manga_comick_meta.json
│   └── raw/                       # Raw scraped data, animeapi.json, and counts.json
└── generator/
    ├── main.py                    # Entry point for scraping, downloading, and mapping
    ├── comick_scraper.py          # Comick API scraper
    ├── mapper.py                  # ID normalization, enrichment, and output generation
    └── misc.py                    # Utilities (entry counts and timing stats)
```

## Database Files

All generated datasets are stored in `database/` as compact JSON (minified with `orjson`):

| File | Description |
| :--- | :--- |
| `comick_anime_comick_ids.json` | Normalized external IDs for Comick anime entries |
| `comick_anime_comick_filled_ids.json` | Comick anime external IDs enriched with `animeApi` |
| `comick_anime_comick_meta.json` | Metadata for Comick anime entries (e.g., cover URLs) |
| `comick_manga_comick_ids.json` | Normalized external IDs for Comick manga entries |
| `comick_manga_comick_meta.json` | Metadata for Comick manga entries (e.g., cover URLs) |
| `raw/counts.json` | Entry counts and scrape duration statistics |

You can consume these files directly via GitHub raw URLs, for example:

```text
https://raw.githubusercontent.com/THR3ATB3AR/comick-dev-mapping/main/database/comick_anime_comick_filled_ids.json
https://raw.githubusercontent.com/THR3ATB3AR/comick-dev-mapping/main/database/comick_manga_comick_ids.json
```

## Running Locally

### Prerequisites

- Python 3.12+
- Dependencies: `requests`, `orjson`

### Setup & Execution

1. Clone the repository:
   ```bash
   git clone https://github.com/THR3ATB3AR/comick-dev-mapping.git
   cd comick-dev-mapping
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install requests orjson
   ```

3. Run the generator from the repository root:
   ```bash
   python generator/main.py
   ```

This will:
1. Scrape Comick `anime` and `manga` entries into `database/raw/`.
2. Download the latest `animeapi.json` into `database/raw/animeapi.json`.
3. Generate the normalized ID, enriched ID, and metadata files in `database/`.

## Automation

The [Update Comick Mappings](.github/workflows/update-mappings.yml) GitHub Actions workflow runs automatically every Sunday at `03:00 UTC` (`cron: '0 3 * * 0'`) and can also be triggered manually via `workflow_dispatch`. If any files in `database/` change, the workflow commits and pushes them automatically.
