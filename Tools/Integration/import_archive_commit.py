"""Recreate a GitHub commit object from its source archive without HTTPS Git."""

import argparse
from datetime import datetime
import subprocess
import zipfile


def quote_path(path):
    raw = path.encode("utf-8")
    output = bytearray(b'"')
    for value in raw:
        if value in (ord('"'), ord("\\")):
            output.extend(b"\\")
            output.append(value)
        elif value == 10:
            output.extend(b"\\n")
        elif value == 13:
            output.extend(b"\\r")
        elif value == 9:
            output.extend(b"\\t")
        elif value < 32 or value == 127:
            output.extend(f"\\{value:03o}".encode("ascii"))
        else:
            output.append(value)
    output.extend(b'"')
    return bytes(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--message", required=True)
    parser.add_argument("--author-name", required=True)
    parser.add_argument("--author-email", required=True)
    parser.add_argument("--date", required=True)
    parser.add_argument("--timezone", default="+0800")
    arguments = parser.parse_args()

    moment = datetime.fromisoformat(arguments.date.replace("Z", "+00:00"))
    timestamp = int(moment.timestamp())
    message = (
        arguments.message.encode("utf-8")
        if arguments.message.endswith("\n")
        else (arguments.message + "\n").encode("utf-8")
    )

    stream = bytearray()
    stream.extend(f"commit {arguments.ref}\n".encode())
    stream.extend(b"mark :1\n")
    stream.extend(
        (
            f"author {arguments.author_name} <{arguments.author_email}> "
            f"{timestamp} {arguments.timezone}\n"
        ).encode()
    )
    stream.extend(
        (
            f"committer {arguments.author_name} <{arguments.author_email}> "
            f"{timestamp} {arguments.timezone}\n"
        ).encode()
    )
    stream.extend(f"data {len(message)}\n".encode())
    stream.extend(message)
    stream.extend(f"from {arguments.parent}\n".encode())
    stream.extend(b"deleteall\n")

    with zipfile.ZipFile(arguments.zip) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        root_prefix = entries[0].filename.split("/", 1)[0] + "/"
        for entry in sorted(entries, key=lambda item: item.filename):
            relative = entry.filename
            if relative.startswith(root_prefix):
                relative = relative[len(root_prefix):]
            content = archive.read(entry)
            stream.extend(b"M 100644 inline ")
            stream.extend(quote_path(relative))
            stream.extend(b"\n")
            stream.extend(f"data {len(content)}\n".encode())
            stream.extend(content)
            stream.extend(b"\n")

    result = subprocess.run(
        [
            "git",
            "fast-import",
            "--force",
            "--quiet",
            "--date-format=raw",
        ],
        input=bytes(stream),
        check=True,
        capture_output=True,
    )
    if result.stderr:
        print(result.stderr.decode("utf-8", errors="replace"))


main()
