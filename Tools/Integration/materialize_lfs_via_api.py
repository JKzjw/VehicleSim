"""Materialize staged LFS pointers through GitHub's Contents API."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPO = "JKzjw/VehicleSim"
RANGE_DOWNLOAD_THRESHOLD = 2 * 1024 * 1024
RANGE_DOWNLOAD_CHUNK = 1024 * 1024
RANGE_DOWNLOAD_WORKERS = 8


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


def github_credentials():
    supplied_token = os.environ.get("VEHICLESIM_GH_TOKEN")
    if supplied_token:
        return (
            os.environ.get("VEHICLESIM_GH_USER", "x-access-token"),
            supplied_token,
        )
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
    return values.get("username") or "x-access-token", values["password"]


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


def write_verified_response(
    response,
    path,
    oid,
    expected_size,
    source,
):
    full_path = PROJECT_ROOT / path
    digest = hashlib.sha256()
    written = 0
    last_report = time.monotonic()
    with tempfile.NamedTemporaryFile(
        prefix=full_path.name + ".",
        suffix=".materialize",
        dir=full_path.parent,
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
            digest.update(chunk)
            written += len(chunk)
            now = time.monotonic()
            if now - last_report >= 5.0:
                print(
                    f"download source={source} path={path} "
                    f"bytes={written}/{expected_size}",
                    flush=True,
                )
                last_report = now
    if written != expected_size:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Size mismatch for {path}: {written} != {expected_size}"
        )
    actual_oid = digest.hexdigest()
    if actual_oid != oid:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"SHA-256 mismatch for {path}: {actual_oid} != {oid}"
        )
    os.replace(temp_path, full_path)


def write_verified_chunks(
    download_url,
    path,
    oid,
    expected_size,
):
    full_path = PROJECT_ROOT / path
    part_dir = PROJECT_ROOT / "Intermediate" / "LFSMaterialize" / oid
    part_dir.mkdir(parents=True, exist_ok=True)
    ranges = [
        (start, min(start + RANGE_DOWNLOAD_CHUNK, expected_size) - 1)
        for start in range(0, expected_size, RANGE_DOWNLOAD_CHUNK)
    ]
    part_paths = [
        part_dir / f"{index:05d}.part"
        for index in range(len(ranges))
    ]
    progress_lock = threading.Lock()
    completed_bytes = sum(
        part.stat().st_size
        for part in part_paths
        if part.is_file()
    )
    last_report = time.monotonic()

    def download_range(index, byte_range, part_path):
        nonlocal completed_bytes, last_report
        start, end = byte_range
        expected = end - start + 1
        if part_path.is_file() and part_path.stat().st_size == expected:
            return
        if part_path.exists():
            part_path.unlink()
        request = urllib.request.Request(
            download_url,
            headers={
                "Range": f"bytes={start}-{end}",
                "User-Agent": "VehicleSim-A-LFS-Materializer",
            },
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            if response.status != 206:
                raise RuntimeError(
                    f"Range unsupported for {path}: HTTP {response.status}"
                )
            body = response.read()
        if len(body) != expected:
            raise RuntimeError(
                f"Range size mismatch for {path} [{start}-{end}]: "
                f"{len(body)} != {expected}"
            )
        incoming_path = part_path.with_suffix(".incoming")
        incoming_path.write_bytes(body)
        os.replace(incoming_path, part_path)
        with progress_lock:
            completed_bytes += len(body)
            now = time.monotonic()
            if now - last_report >= 5.0:
                print(
                    f"download source=lfs-range path={path} "
                    f"bytes={completed_bytes}/{expected_size}",
                    flush=True,
                )
                last_report = now

    try:
        with ThreadPoolExecutor(
            max_workers=min(RANGE_DOWNLOAD_WORKERS, len(ranges))
        ) as executor:
            futures = [
                executor.submit(
                    download_range,
                    index,
                    byte_range,
                    part_paths[index],
                )
                for index, byte_range in enumerate(ranges)
            ]
            for future in as_completed(futures):
                future.result()
    except RuntimeError as error:
        if "Range unsupported" not in str(error):
            raise
        return False

    digest = hashlib.sha256()
    written = 0
    with tempfile.NamedTemporaryFile(
        prefix=full_path.name + ".",
        suffix=".materialize",
        dir=full_path.parent,
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)
        for index, byte_range in enumerate(ranges):
            part_path = part_paths[index]
            expected = byte_range[1] - byte_range[0] + 1
            if not part_path.is_file() or part_path.stat().st_size != expected:
                temp_path.unlink(missing_ok=True)
                raise RuntimeError(
                    f"Missing range part for {path}: "
                    f"{part_path} expected={expected}"
                )
            part = part_path.read_bytes()
            handle.write(part)
            digest.update(part)
            written += len(part)
    if written != expected_size:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Size mismatch for {path}: {written} != {expected_size}"
        )
    actual_oid = digest.hexdigest()
    if actual_oid != oid:
        temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"SHA-256 mismatch for {path}: {actual_oid} != {oid}"
        )
    os.replace(temp_path, full_path)
    for part_path in part_paths:
        part_path.unlink(missing_ok=True)
    try:
        part_dir.rmdir()
    except OSError:
        pass
    return True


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
    authorized_request = urllib.request.Request(
        download_url,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "VehicleSim-A-LFS-Materializer",
        },
    )
    try:
        with urllib.request.urlopen(authorized_request, timeout=60) as response:
            write_verified_response(
                response,
                path,
                oid,
                expected_size,
                "contents",
            )
            return
    except urllib.error.HTTPError as error:
        if error.code not in {401, 403, 404}:
            raise
        # Signed Contents API download URLs can reject an Authorization
        # header even when the metadata request itself succeeded.
        signed_request = urllib.request.Request(
            download_url,
            headers={"User-Agent": "VehicleSim-A-LFS-Materializer"},
        )
        with urllib.request.urlopen(signed_request, timeout=60) as response:
            write_verified_response(
                response,
                path,
                oid,
                expected_size,
                "contents-signed",
            )


def materialize_from_lfs_batch(
    username,
    token,
    path,
    oid,
    expected_size,
):
    request_body = json.dumps(
        {
            "operation": "download",
            "transfers": ["basic"],
            "objects": [{"oid": oid, "size": expected_size}],
        }
    ).encode("utf-8")
    basic_token = base64.b64encode(
        f"{username}:{token}".encode("utf-8")
    ).decode("ascii")
    batch_request = urllib.request.Request(
        f"https://github.com/{REPO}.git/info/lfs/objects/batch",
        data=request_body,
        headers={
            "Authorization": f"Basic {basic_token}",
            "Accept": "application/vnd.git-lfs+json",
            "Content-Type": "application/vnd.git-lfs+json",
            "User-Agent": "VehicleSim-A-LFS-Materializer",
        },
        method="POST",
    )
    with urllib.request.urlopen(batch_request, timeout=60) as response:
        payload = json.loads(response.read())

    objects = payload.get("objects") or []
    if len(objects) != 1:
        raise RuntimeError(f"LFS batch returned {len(objects)} objects for {path}")
    batch_object = objects[0]
    if batch_object.get("error"):
        raise RuntimeError(
            f"LFS batch error for {path}: {batch_object['error']}"
        )
    download_url = (
        batch_object.get("actions", {})
        .get("download", {})
        .get("href")
    )
    if not download_url:
        raise RuntimeError(f"LFS batch returned no download URL for {path}")
    if (
        expected_size >= RANGE_DOWNLOAD_THRESHOLD
        and write_verified_chunks(
            download_url,
            path,
            oid,
            expected_size,
        )
    ):
        return
    signed_request = urllib.request.Request(
        download_url,
        headers={"User-Agent": "VehicleSim-A-LFS-Materializer"},
    )
    with urllib.request.urlopen(signed_request, timeout=60) as response:
        write_verified_response(
            response,
            path,
            oid,
            expected_size,
            "lfs-batch",
        )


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

    username, token = github_credentials()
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
        for attempt in range(1, 9):
            try:
                try:
                    materialize_from_lfs_batch(
                        username,
                        token,
                        relative_path,
                        oid,
                        expected_size,
                    )
                except Exception as batch_error:
                    print(
                        f"lfsBatchFallback path={relative_path} "
                        f"error={batch_error}",
                        flush=True,
                    )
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
