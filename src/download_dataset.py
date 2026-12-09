#!/usr/bin/env python3
"""Download 2019–2024 crash records from the DVRPC ArcGIS feature service."""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


PACKAGE_URL = (
    "https://catalog.dvrpc.org/api/3/action/package_show"
    "?id=pennsylvania-crash-data-2019-2024-points"
)
FIELD_ALIASES = {
    "crash_year": ("crash_year", "year"),
    "crash_month": ("crash_month", "month"),
    "crash_day": ("crash_day", "day"),
    "crash_date": ("crash_date", "date"),
    "crash_time": ("crash_time", "crash_hour", "hour"),
    "county": ("county",),
    "weather_condition": ("weather_condition", "weather1", "weather"),
    "road_condition": ("road_condition", "surface_condition"),
    "illumination": ("illumination", "light_condition"),
    "roadway_type": ("roadway_type", "road_type", "functional_class"),
    "intersection_type": ("intersection_type",),
    "speed_limit": ("speed_limit",),
    "latitude": ("latitude", "lat"),
    "longitude": ("longitude", "lon", "long"),
    "max_severity_level": ("max_severity_level",),
}


def _json_request(url: str, *, attempts: int = 4) -> dict[str, object]:
    request = urllib.request.Request(
        url, headers={"User-Agent": "PA-Winter-Crash-441/1.0"}
    )
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError):
            if attempt + 1 == attempts:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("Request retry loop ended unexpectedly.")


def _query_url(endpoint: str, params: dict[str, object]) -> str:
    return f"{endpoint}/query?{urllib.parse.urlencode(params)}"


def download(output: Path) -> int:
    metadata = _json_request(PACKAGE_URL)
    if not metadata.get("success"):
        raise RuntimeError("DVRPC catalog did not return dataset metadata.")
    resources = metadata["result"].get("resources", [])
    layer_url = next(
        (
            resource["url"].rstrip("/")
            for resource in resources
            if resource.get("name") == "Esri Rest API" and resource.get("url")
        ),
        None,
    )
    if not layer_url:
        raise RuntimeError("DVRPC dataset metadata has no Esri Feature Service URL.")

    layer = _json_request(f"{layer_url}?f=pjson")
    fields = layer.get("fields", [])
    year_field = next(
        (field for field in fields if field.get("name", "").lower() == "crash_year"),
        None,
    )
    if not year_field:
        raise RuntimeError("The crash layer does not expose a crash_year field.")
    field_name = year_field["name"]
    if "string" in year_field.get("type", "").lower():
        where = f"{field_name} >= '2019' AND {field_name} <= '2024'"
    else:
        where = f"{field_name} >= 2019 AND {field_name} <= 2024"

    ids_result = _json_request(
        _query_url(
            layer_url,
            {
                "where": where,
                "returnIdsOnly": "true",
                "returnGeometry": "false",
                "f": "json",
            },
        )
    )
    object_ids = ids_result.get("objectIds")
    if not object_ids:
        raise RuntimeError("The source returned no records for 2019–2024.")
    object_id_field = ids_result.get("objectIdFieldName") or layer.get(
        "objectIdField", "OBJECTID"
    )
    available = {field["name"].lower(): field["name"] for field in fields}
    names = list(
        dict.fromkeys(
            available[alias]
            for aliases in FIELD_ALIASES.values()
            for alias in aliases
            if alias in available
        )
    )
    missing = [
        required
        for required in ("max_severity_level",)
        if required not in available
    ]
    if "crash_date" not in available and not {
        "crash_year",
        "crash_month",
    }.issubset(available):
        missing.append("crash_date or (crash_year and crash_month)")
    if missing:
        raise RuntimeError(f"Crash layer is missing required fields: {missing}")
    output.parent.mkdir(parents=True, exist_ok=True)
    rows_written = 0
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=names, extrasaction="ignore")
        writer.writeheader()
        for start in range(0, len(object_ids), 500):
            batch = object_ids[start : start + 500]
            response = _json_request(
                _query_url(
                    layer_url,
                    {
                        "objectIds": ",".join(map(str, batch)),
                        "outFields": ",".join(names),
                        "returnGeometry": "false",
                        "f": "json",
                    },
                )
            )
            features = response.get("features", [])
            if not features:
                raise RuntimeError(
                    f"Feature service returned no rows for records {start}–{start + len(batch)}."
                )
            for feature in features:
                attributes = feature.get("attributes", {})
                if attributes:
                    writer.writerow(attributes)
                    rows_written += 1
            print(f"Downloaded {rows_written:,} / {len(object_ids):,} records")
    if rows_written != len(object_ids):
        raise RuntimeError(
            f"Expected {len(object_ids):,} features but downloaded {rows_written:,}."
        )
    print(f"Saved {rows_written:,} rows to {output} (object id: {object_id_field})")
    return rows_written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("data/raw/pa-crashes-2019-2024.csv")
    )
    args = parser.parse_args()
    download(args.output)


if __name__ == "__main__":
    main()
