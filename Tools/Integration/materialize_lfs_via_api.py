"""Materialize staged LFS pointers through GitHub's Contents API."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPO = "JKzjw/VehicleSim"


def run_git(*arguments):
    result = subprocess.run(
        ["git", *arguments],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(arguments)} failed: "
            f"{result.returncode}: {result.stderr}"
        )
    return result.stdout


def github_credential():
    supplied_token = os.environ.get("VEHICLESIM_GH_TOKEN")
    if supplied_token:
        return supplied_token
    request = (
        "protocol=https\n"
        "host=github.com\n"
        f"path={REPO}.git\n"
        "\n"
    )
    result = subprocess.run(
        ["git", "credential", "fill"],
        cwd=str(PROJECT_ROOT),
        input=request,
        check=True,
        capture_output=True,
        text=True,
    )
    values = {}
    for line in result.stdout.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    if not values.get("password"):
        raise RuntimeError("GitHub credential helper returned no password")
    return values["password"]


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
    algorithm, oid = values["oid"].split(":", 1)
    if algorithm != "sha256":
        raise RuntimeError(f"Unsupported LFS algorithm in {path}")
    return oid, int(values["size"])


def staged_paths():
    output = run_git(
        "-c",
        "core.quotepath=false",
        "diff",
        "--cached",
        "--name-only",
        "--diff-filter=AM",
    )
    return [Path(line) for line in output.splitlines() if line]


def contents_entry(token, path, ref):
    relative = path.as_posix()
    encoded = urllib.parse.quote(relative, safe="/")
    url = (
        f"https://api.github.com/repos/{REPO}/contents/"
        f"{encoded}?ref={urllib.parse.quote(ref)}"
    )
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "VehicleSim-A-LFS-Materializer",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def materialize(token, path, ref, oid, expected_size):
    entry = contents_entry(token, path, ref)
    download_url = entry.get("download_url")
    if not download_url:
        raise RuntimeError(f"No download URL for {path}")
    request = urllib.request.Request(
        download_url,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "VehicleSim-A-LFS-Materializer",
        },
    )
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
    full_path = PROJECT_ROOT / path
    with tempfile.NamedTemporaryFile(
        prefix=full_path.name + ".",
        suffix=".materialize",
        dir=full_path.parent,
        delete=False,
    ) as handle:
        handle.write(content)
        temp_path = Path(handle.name)
    os.replace(temp_path, full_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", required=True)
    parser.add_argument("--root", action="append", default=[])
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("paths", nargs="*")
    arguments = parser.parse_args()

    paths = [Path(path) for path in arguments.paths]
    if not paths and arguments.root:
        for root_name in arguments.root:
            root = PROJECT_ROOT / root_name
            if not root.exists():
                continue
            for candidate in root.rglob("*"):
                if candidate.is_file() and pointer_info(candidate) is not None:
                    paths.append(candidate.relative_to(PROJECT_ROOT))
    if not paths:
        paths = staged_paths()

    token = github_credential()
    pending = []
    skipped = 0
    for relative_path in paths:
        full_path = PROJECT_ROOT / relative_path
        if not full_path.is_file():
            continue
        info = pointer_info(full_path)
        if info is None:
            skipped += 1
            continue
        oid, expected_size = info
        pending.append((relative_path, oid, expected_size))

    count = 0
    total_bytes = 0
    def materialize_with_retry(relative_path, oid, expected_size):
        last_error = None
        for attempt in range(1, 4):
            try:
                materialize(
                    token,
                    relative_path,
                    arguments.ref,
                    oid,
                    expected_size,
                )
                return
            except Exception as error:
                last_error = error
                print(
                    f"retry={attempt} path={relative_path} error={error}",
                    flush=True,
                )
                time.sleep(attempt * 2)
        raise last_error

    with ThreadPoolExecutor(max_workers=max(1, arguments.workers)) as executor:
        futures = {
            executor.submit(
                materialize_with_retry,
                relative_path,
                oid,
                expected_size,
            ): (relative_path, expected_size)
            for relative_path, oid, expected_size in pending
        }
        for future in as_completed(futures):
            relative_path, expected_size = futures[future]
            future.result()
            count += 1
            total_bytes += expected_size
            if count % 20 == 0 or count == len(pending):
                print(
                    f"materialized={count}/{len(pending)} "
                    f"last={relative_path} bytes={total_bytes}",
                    flush=True,
                )
    print(
        f"LFS_API_MATERIALIZED count={count} bytes={total_bytes} "
        f"nonPointers={skipped}",
        flush=True,
    )


main()
