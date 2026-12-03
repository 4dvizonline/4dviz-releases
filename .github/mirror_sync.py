import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone

RELEASES = [
    {
        "app_id": "4dviz-tracker",
        "tag": "4dviz-tracker-v0.2.10",
        "file": "/tmp/assets/4dviz-tracker-portable-0.2.10.exe",
    },
    {
        "app_id": "4dviz-mailops",
        "tag": "4dviz-mailops-v1.9.12",
        "file": "/tmp/assets/MailOps.Setup.1.9.12.exe",
    },
    {
        "app_id": "4dviz-panorama",
        "tag": "4dviz-panorama-v1.1.0",
        "file": "/tmp/assets/Panorama-portable-1.1.0.exe",
    },
]


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def main() -> None:
    raw = subprocess.check_output(
        ["gh", "api", "repos/4dvizonline/4dviz-releases/releases?per_page=30"],
        text=True,
    )
    gh_releases = json.loads(raw)
    by_tag = {r["tag_name"]: r for r in gh_releases}

    catalog_path = os.path.join("catalog", "catalog.json")
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    catalog["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    meta_by_app = {}
    for item in RELEASES:
        rel_obj = by_tag[item["tag"]]
        asset = rel_obj["assets"][0]
        meta_by_app[item["app_id"]] = {
            "assetId": int(asset["id"]),
            "downloadUrl": asset["browser_download_url"],
            "sha256": sha256_file(item["file"]),
            "sizeBytes": int(os.path.getsize(item["file"])),
        }

    for app in catalog["apps"]:
        app["repo"] = {"owner": "4dvizonline", "name": "4dviz-releases"}
        if app["id"] in meta_by_app and app.get("releases"):
            info = meta_by_app[app["id"]]
            app["releases"][0]["assetId"] = info["assetId"]
            app["releases"][0]["sha256"] = info["sha256"]
            app["releases"][0]["sizeBytes"] = info["sizeBytes"]
            app["releases"][0]["downloadUrl"] = info["downloadUrl"]

    with open(catalog_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
