from pathlib import Path
from typing import Any, Dict, List, Optional
import orjson


COMICK_COVER_BASE_URL = "https://meo.comick.pictures/"


def load_json(filepath: str | Path) -> Any:
    with Path(filepath).open("rb") as f:
        return orjson.loads(f.read())


def save_json(data: Any, filepath: str | Path, pretty: bool = False) -> None:
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    option = orjson.OPT_INDENT_2 if pretty else 0
    with path.open("wb") as f:
        f.write(orjson.dumps(data, option=option))


def _normalize_id(val: Any) -> Optional[str]:
    """Normalizes ID (e.g. int 220955 -> str '220955') for safe comparison."""
    if val is None or val == "":
        return None
    return str(val).strip()


def _extract_poster_url(item: Dict[str, Any]) -> Optional[str]:
    """Builds full cover URL from the first element of md_covers."""
    covers = item.get("md_covers")
    if covers and isinstance(covers, list) and len(covers) > 0:
        b2key = covers[0].get("b2key")
        if b2key:
            return f"{COMICK_COVER_BASE_URL}{b2key}"
    return None


def build_animeapi_indexes(animeapi_data: List[Dict[str, Any]]) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """
    Creates fast O(1) search indexes for the local animeapi JSON.
    """
    indexes = {
        "anilist": {},
        "myanimelist": {},
        "slug": {},
    }

    for entry in animeapi_data:
        al_id = _normalize_id(entry.get("anilist"))
        mal_id = _normalize_id(entry.get("myanimelist"))
        slug = entry.get("animeplanet")

        if al_id:
            indexes["anilist"][al_id] = entry
        if mal_id:
            indexes["myanimelist"][mal_id] = entry
        if slug:
            indexes["slug"][slug.lower()] = entry

    return indexes


def enrich_external_ids(
    comick_ext_ids: Dict[str, Any],
    slug: Optional[str],
    indexes: Optional[Dict[str, Dict[str, Dict[str, Any]]]] = None
) -> Dict[str, Optional[str]]:
    """
    Normalizes external_ids, and if `indexes` from animeapi is provided,
    fills missing (null) values.
    """
    result = {
        "anilist": _normalize_id(comick_ext_ids.get("anilist")),
        "myanimelist": _normalize_id(comick_ext_ids.get("myanimelist")),
        "mangabaka": _normalize_id(comick_ext_ids.get("mangabaka")),
        "mangaupdates": _normalize_id(comick_ext_ids.get("mangaupdates")),
    }

    if indexes is None or all(result.values()):
        return result

    matched_entry = None
    if result["anilist"] and result["anilist"] in indexes["anilist"]:
        matched_entry = indexes["anilist"][result["anilist"]]
    elif result["myanimelist"] and result["myanimelist"] in indexes["myanimelist"]:
        matched_entry = indexes["myanimelist"][result["myanimelist"]]
    elif slug and slug.lower() in indexes["slug"]:
        matched_entry = indexes["slug"][slug.lower()]

    if matched_entry:
        if result["anilist"] is None:
            result["anilist"] = _normalize_id(matched_entry.get("anilist"))
        if result["myanimelist"] is None:
            result["myanimelist"] = _normalize_id(matched_entry.get("myanimelist"))
        if result["mangabaka"] is None:
            result["mangabaka"] = _normalize_id(matched_entry.get("mangabaka"))
        if result["mangaupdates"] is None:
            result["mangaupdates"] = _normalize_id(matched_entry.get("mangaupdates"))

    return result


def process_comick_raw(
    raw_filepath: str | Path,
    output_dir: str | Path,
    prefix: str,
    animeapi_filepath: Optional[str | Path] = None,
    pretty: bool = False
) -> None:
    raw_items: List[Dict[str, Any]] = load_json(raw_filepath)
    out_path = Path(output_dir)

    indexes = None
    if animeapi_filepath and Path(animeapi_filepath).exists():
        animeapi_data = load_json(animeapi_filepath)
        indexes = build_animeapi_indexes(animeapi_data)

    ids_only_list = []
    metadata_list = []
    enriched_ids_list = []

    for item in raw_items:
        item_id = item.get("id")
        hid = item.get("hid")
        slug = item.get("slug")
        ext_ids = item.get("external_ids") or {}

        ids_only_list.append({
            "comick": item_id,
            "hid": hid,
            **ext_ids
        })

        final_ext_ids = enrich_external_ids(ext_ids, slug, indexes)

        metadata_list.append({
            "comick": item_id,
            "hid": hid,
            **final_ext_ids,
            "slug": slug,
            "title": item.get("title"),
            "poster_url": _extract_poster_url(item),
            "description": item.get("desc")
        })

        if indexes is not None:
            enriched_ids_list.append({
                "comick": item_id,
                "hid": hid,
                **final_ext_ids
            })

    save_json(ids_only_list, out_path / f"{prefix}_comick_ids.json", pretty=pretty)
    save_json(metadata_list, out_path / f"{prefix}_comick_meta.json", pretty=pretty)

    if indexes is not None:
        save_json(enriched_ids_list, out_path / f"{prefix}_comick_filled_ids.json", pretty=pretty)