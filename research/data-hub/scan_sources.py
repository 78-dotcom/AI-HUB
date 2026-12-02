#!/usr/bin/env python3
"""Read-only sports data source scanner.

Scans public catalog/status/release metadata only. It never downloads data files,
stores source rows, mirrors archives, or copies dataset payloads.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

UA = "MFQ-Data-Scanner/0.1 (+https://github.com/78-dotcom/AI-HUB)"
TIMEOUT = 12
MAX_META_BYTES = 2_000_000

# Public metadata endpoints and repository inventory. Only metadata JSON is read.
SPORTSDATAVERSE_STATUS = "https://raw.githubusercontent.com/sportsdataverse/.github/main/status/ecosystem.json"
REPOSITORIES = [
    "sportsdataverse/sportsdataverse-data",
    "sportsdataverse/sportsdataverse-py",
    "sportsdataverse/nfl-raw",
    "sportsdataverse/fastRhockey",
    "nflverse/nflverse-data",
    "nflverse/nflverse-pbp",
    "JeffSackmann/tennis_atp",
    "JeffSackmann/tennis_wta",
    "cricsheet/cricsheet",
    "statsbomb/open-data",
    "OpenPowerlifting/OpenPowerlifting",
]


def request_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/vnd.github+json, application/json",
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        raw = response.read(MAX_META_BYTES + 1)
        if len(raw) > MAX_META_BYTES:
            raise ValueError("metadata response exceeded safety limit")
        return json.loads(raw.decode("utf-8"))


def scan_repo(repo: str) -> dict[str, Any]:
    url = "https://api.github.com/repos/" + repo
    try:
        meta = request_json(url)
        releases_url = url + "/releases?per_page=5"
        releases = request_json(releases_url)
        assets = []
        for release in releases if isinstance(releases, list) else []:
            for asset in release.get("assets", []):
                assets.append({
                    "release": release.get("tag_name"),
                    "published_at": release.get("published_at"),
                    "name": asset.get("name"),
                    "size_bytes": asset.get("size"),
                    "download_count": asset.get("download_count"),
                    "browser_url": asset.get("browser_download_url"),
                })
        assets.sort(key=lambda x: x.get("size_bytes") or 0, reverse=True)
        return {
            "repository": repo,
            "status": "ok",
            "description": meta.get("description"),
            "stars": meta.get("stargazers_count"),
            "pushed_at": meta.get("pushed_at"),
            "default_branch": meta.get("default_branch"),
            "license_spdx": (meta.get("license") or {}).get("spdx_id"),
            "releases_checked": len(releases) if isinstance(releases, list) else 0,
            "assets_checked": len(assets),
            "largest_assets": assets[:30],
            "metadata_only": True,
        }
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        return {"repository": repo, "status": "error", "error": str(exc), "metadata_only": True}


def scan_sportsdataverse() -> dict[str, Any]:
    try:
        data = request_json(SPORTSDATAVERSE_STATUS)
        # Keep a compact inventory only; never retain source payloads.
        return {
            "source": "SportsDataverse ecosystem status",
            "status": "ok",
            "snapshot_keys": sorted(data.keys()) if isinstance(data, dict) else [],
            "snapshot_preview": data if isinstance(data, (dict, list, str, int, float, bool)) else None,
            "url": SPORTSDATAVERSE_STATUS,
            "metadata_only": True,
        }
    except Exception as exc:
        return {"source": "SportsDataverse ecosystem status", "status": "error", "error": str(exc), "metadata_only": True}


def scan_all(delay: float = 0.4) -> dict[str, Any]:
    if not 0 <= delay <= 5:
        raise ValueError("delay must be between 0 and 5 seconds")
    result: dict[str, Any] = {
        "scanner": "MFQ read-only source scanner",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "mode": "metadata-only",
        "payload_downloads": 0,
        "raw_data_copied": False,
        "persistent_storage_used": False,
        "sportsdataverse_status": scan_sportsdataverse(),
        "repositories": [],
        "notice": "Only public metadata and release asset metadata are inspected. Dataset files are not downloaded or copied.",
    }
    for repo in REPOSITORIES:
        result["repositories"].append(scan_repo(repo))
        time.sleep(delay)
    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    result["repositories_ok"] = sum(x["status"] == "ok" for x in result["repositories"])
    result["repositories_failed"] = len(result["repositories"]) - result["repositories_ok"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="MFQ read-only sports source scanner")
    parser.add_argument("--delay", type=float, default=0.4, help="delay between public API requests")
    args = parser.parse_args()
    try:
        result = scan_all(args.delay)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["repositories_ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
