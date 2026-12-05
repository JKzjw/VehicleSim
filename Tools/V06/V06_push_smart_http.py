import base64
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


REPO = Path(
    r"C:\Users\lhjnc\Documents\Codex\2026-12-01"
    r"\b-b-b-b-b-github\work\VehicleSim_v07_release"
)
TOKEN_FILE = Path(
    r"C:\Users\lhjnc\Desktop\游戏设计与开发实践任务B"
    r"\99_工具\GitHub令牌填写.txt"
)
BRANCH = "feat/b-v06-integration"
BASE_SHA = "25e314cf3689eb1e516f6c1c414d5c2e977f99f3"
REPO_URL = "https://github.com/JKzjw/VehicleSim.git"


def git(*args, input_data=None, text=True):
    command = [
        "git",
        "-c",
        "safe.directory=*",
        "-C",
        str(REPO),
        *args,
    ]
    result = subprocess.run(
        command,
        input=input_data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=text,
        encoding="utf-8" if text else None,
        errors="replace" if text else None,
        check=False,
    )
    if result.returncode != 0:
        stderr = result.stderr if isinstance(result.stderr, str) else ""
        raise RuntimeError(
            f"git {' '.join(args)} failed: {stderr.strip()}"
        )
    return result.stdout


raw_token = TOKEN_FILE.read_text(encoding="utf-8-sig", errors="replace")
match = re.search(
    r"(?:ghp_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    raw_token,
)
if not match:
    raise RuntimeError("GitHub token was not found")
token = match.group(0)
basic = base64.b64encode(
    f"x-access-token:{token}".encode("ascii")
).decode("ascii")
ssl_context = ssl.create_default_context()

head = git("rev-parse", "HEAD").strip()
parent = git("rev-parse", f"{head}^").strip()
if head != git("rev-parse", BRANCH).strip():
    raise RuntimeError("Unexpected local branch HEAD")

if git("merge-base", BASE_SHA, head).strip() != BASE_SHA:
    raise RuntimeError("Remote base is not an ancestor of the push")


def request_json(url, payload):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Basic {basic}",
            "Accept": "application/vnd.git-lfs+json",
            "Content-Type": "application/vnd.git-lfs+json",
            "User-Agent": "git-lfs/3.7.1",
        },
    )
    with urllib.request.urlopen(
        request, timeout=90, context=ssl_context
    ) as response:
        return json.load(response)


git_common_dir = Path(
    git("rev-parse", "--git-common-dir").strip()
)
if not git_common_dir.is_absolute():
    git_common_dir = (REPO / git_common_dir).resolve()
lfs_output = git(
    "lfs", "ls-files", "--long", "HEAD"
).strip().splitlines()
lfs_objects = {}
missing_local = 0
for line in lfs_output:
    parts = line.split()
    if len(parts) < 2:
        continue
    oid = parts[0].removeprefix("sha256:")
    relative_path = line[len(parts[0]) :].strip()
    if relative_path.startswith("* "):
        relative_path = relative_path[2:]
    object_path = (
        git_common_dir / "lfs" / "objects" / oid[:2] / oid[2:4] / oid
    )
    if not object_path.is_file():
        missing_local += 1
        continue
    lfs_objects[oid] = {
        "oid": oid,
        "size": object_path.stat().st_size,
        "path": object_path,
    }

print(
    f"AVAILABLE_LFS_OBJECTS={len(lfs_objects)} "
    f"MISSING_LOCAL={missing_local}",
    flush=True,
)
lfs_url = (
    "https://github.com/JKzjw/VehicleSim.git/info/lfs/objects/batch"
)
uploaded = 0
existing = 0
oids = sorted(lfs_objects)
for offset in range(0, len(oids), 100):
    chunk = oids[offset : offset + 100]
    response = request_json(
        lfs_url,
        {
            "operation": "upload",
            "transfers": ["basic"],
            "objects": [
                {
                    "oid": oid,
                    "size": lfs_objects[oid]["size"],
                }
                for oid in chunk
            ],
        },
    )
    for item in response.get("objects", []):
        oid = item["oid"]
        if "error" in item:
            raise RuntimeError(
                f"LFS batch error for {oid}: {item['error']}"
            )
        actions = item.get("actions") or {}
        upload = actions.get("upload")
        if not upload:
            existing += 1
            continue
        data = lfs_objects[oid]["path"].read_bytes()
        put_request = urllib.request.Request(
            upload["href"],
            data=data,
            method="PUT",
            headers=upload.get("header", {}),
        )
        with urllib.request.urlopen(
            put_request, timeout=180, context=ssl_context
        ) as put_response:
            if put_response.status not in (200, 201, 204):
                raise RuntimeError(
                    f"LFS upload failed {oid}: {put_response.status}"
                )
        verify = actions.get("verify")
        if verify:
            verify_headers = dict(verify.get("header", {}))
            verify_headers.setdefault(
                "Content-Type", "application/vnd.git-lfs+json"
            )
            verify_request = urllib.request.Request(
                verify["href"],
                data=json.dumps(
                    {
                        "oid": oid,
                        "size": lfs_objects[oid]["size"],
                    }
                ).encode("utf-8"),
                method="POST",
                headers=verify_headers,
            )
            with urllib.request.urlopen(
                verify_request, timeout=60, context=ssl_context
            ) as verify_response:
                if verify_response.status not in (200, 201, 204):
                    raise RuntimeError(
                        f"LFS verify failed {oid}: "
                        f"{verify_response.status}"
                    )
        uploaded += 1

print(f"LFS_UPLOADED={uploaded}", flush=True)
print(f"LFS_EXISTING={existing}", flush=True)

pack = git(
    "pack-objects",
    "--stdout",
    "--revs",
    "--delta-base-offset",
    input_data=f"{head}\n^{BASE_SHA}\n".encode("utf-8"),
    text=False,
)
if not pack.startswith(b"PACK"):
    raise RuntimeError("git pack-objects did not produce a pack")


def pkt_line(payload):
    return f"{len(payload) + 4:04x}".encode("ascii") + payload


capabilities = (
    b"\x00 report-status side-band-64k ofs-delta "
    b"agent=test-push object-format=sha1\n"
)
command = (
    b"0" * 40
    + b" "
    + head.encode("ascii")
    + b" refs/heads/"
    + BRANCH.encode("ascii")
    + capabilities
)
body = pkt_line(command) + b"0000" + pack

push_request = urllib.request.Request(
    "https://github.com/JKzjw/VehicleSim.git/git-receive-pack",
    data=body,
    method="POST",
    headers={
        "Authorization": f"Basic {basic}",
        "Accept": "application/x-git-receive-pack-result",
        "Content-Type": "application/x-git-receive-pack-request",
        "User-Agent": "git/2.51.0",
    },
)
try:
    with urllib.request.urlopen(
        push_request, timeout=180, context=ssl_context
    ) as response:
        response_body = response.read()
        print(f"RECEIVE_PACK_STATUS={response.status}")
        print(
            "RECEIVE_PACK_BYTES="
            + str(len(response_body))
        )
        print(
            "RECEIVE_PACK_TEXT="
            + response_body[:2000]
            .decode("utf-8", errors="replace")
            .replace("\x00", " ")
            .replace("\n", " ")
        )
        if (
            b"pre-receive hook declined" in response_body
            or b"error: GH" in response_body
        ):
            raise RuntimeError("receive-pack rejected the branch")
except urllib.error.HTTPError as error:
    message = error.read().decode("utf-8", errors="replace")
    raise RuntimeError(
        f"receive-pack HTTP {error.code}: {message[:1000]}"
    ) from error

time.sleep(1)
print(f"SMART_HTTP_PUSH_DONE={head}", flush=True)
