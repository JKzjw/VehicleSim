"""Materialize V06 Git LFS files through GitHub's official Contents API.

The Git LFS batch endpoint can be blocked on some networks while the GitHub
Contents API remains reachable. This helper downloads each V06 LFS pointer's
official media URL and verifies the SHA-256 and byte count from the pointer.

Required environment:
    VEHICLESIM_GITHUB_TOKEN
"""

import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import urllib.parse
import urllib.request


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPO = "JKzjw/VehicleSim"
REF = os.environ.get(
    "VEHICLESIM_V06_REF",
    "bbd058676695f0fd40393b0c9153822c2c992f6c",
)
ROOTS = (
    PROJECT_ROOT / "Content/VehicleSim/Art/Vehicles/V06_MPV",
    PROJECT_ROOT / "Docs/Images/V06",
    PROJECT_ROOT / "Docs/V06",
)
TOKEN = os.environ.get("VEHICLESIM_GITHUB_TOKEN")

if not TOKEN:
    raise RuntimeError("Missing VEHICLESIM_GITHUB_TOKEN")

API_HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "User-Agent": "VehicleSim-A-LFS-Materializer",
}
FILE_HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "User-Agent": "VehicleSim-A-LFS-Materializer",
}


def pointer_info(path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0] != "version https://git-lfs.github.com/spec/v1":
        return None
    values = dict(
        line.split(maxsplit=1)
        for line in lines[1:]
        if len(line.split(maxsplit=1)) == 2
    )
    try:
        algorithm, oid = values["oid"].split(":", 1)
        if algorithm != "sha256":
            return None
        return oid, int(values["size"])
    except (KeyError, ValueError):
        return None


def github_path(path):
    relative = path.relative_to(PROJECT_ROOT).as_posix()
    return urllib.parse.quote(relative, safe="/")


def contents_entry(path):
    url = (
        f"https://api.github.com/repos/{REPO}/contents/"
        f"{github_path(path)}?ref={REF}"
    )
    request = urllib.request.Request(url, headers=API_HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def materialize(path, oid, expected_size):
    entry = contents_entry(path)
    download_url = entry.get("download_url")
    if not download_url:
        raise RuntimeError(f"No GitHub download URL for {path}")

    request = urllib.request.Request(download_url, headers=FILE_HEADERS)
    with urllib.request.urlopen(request, timeout=180) as response:
        content = response.read()

    if len(content) != expected_size:
        raise RuntimeError(
            f"Size mismatch for {path}: {len(content)} != {expected_size}"
        )
    actual_oid = hashlib.sha256(content).hexdigest()
    if actual_oid != oid:
        raise RuntimeError(
            f"SHA-256 mismatch for {path}: {actual_oid} != {oid}"
        )

    with tempfile.NamedTemporaryFile(
        prefix=path.name + ".",
        suffix=".lfs-materialize",
        dir=path.parent,
        delete=False,
    ) as handle:
        handle.write(content)
        temp_path = Path(handle.name)
    os.replace(temp_path, path)


def main():
    count = 0
    total_bytes = 0
    for root in ROOTS:
        if not root.exists():
            print(f"missing_root={root}")
            continue
        pointers = 0
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            info = pointer_info(path)
            if info is None:
                continue
            pointers += 1
            oid, expected_size = info
            materialize(path, oid, expected_size)
            count += 1
            total_bytes += expected_size
            if count % 20 == 0:
                print(
                    f"materialized={count} bytes={total_bytes}",
                    flush=True,
                )
            time.sleep(0.02)
        print(f"root={root} pointers={pointers}", flush=True)
    print(
        f"V06_LFS_MATERIALIZED count={count} bytes={total_bytes}",
        flush=True,
    )


main()
