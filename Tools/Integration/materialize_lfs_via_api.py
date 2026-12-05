"""Materialize staged LFS pointers through GitHub's Contents API."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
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
    parser.add_argument("paths", nargs="*")
    arguments = parser.parse_args()

    paths = [Path(path) for path in arguments.paths]
    if not paths:
        paths = staged_paths()

    token = github_credential()
    count = 0
    total_bytes = 0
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
        materialize(
            token,
            relative_path,
            arguments.ref,
            oid,
            expected_size,
        )
        count += 1
        total_bytes += expected_size
        print(f"materialized={relative_path} bytes={expected_size}", flush=True)
    print(
        f"LFS_API_MATERIALIZED count={count} bytes={total_bytes} "
        f"nonPointers={skipped}",
        flush=True,
    )


main()
