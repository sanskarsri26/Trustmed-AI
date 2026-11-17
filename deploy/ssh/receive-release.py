#!/usr/bin/env python3
"""Receive one checksum-verified archive through a forced SSH command."""

import fcntl
import hashlib
import hmac
import os
import re
import select
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_BYTES = 16 * 1024 * 1024
COMMAND = re.compile(r"deploy ([0-9a-f]{40}) ([0-9a-f]{64})")
INCOMING = Path("/var/lib/trustmed-deploy/incoming")


def receive(descriptor, destination, expected_digest, timeout=120):
    deadline = time.monotonic() + timeout
    digest = hashlib.sha256()
    total = 0
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([descriptor], [], [], remaining)[0]:
            raise ValueError("Release upload timed out")
        chunk = os.read(descriptor, 65536)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_BYTES:
            raise ValueError("Release exceeds the 16 MiB upload limit")
        destination.write(chunk)
        digest.update(chunk)
    if not total or not hmac.compare_digest(digest.hexdigest(), expected_digest):
        raise ValueError("Release checksum mismatch")


def main():
    match = COMMAND.fullmatch(os.environ.get("SSH_ORIGINAL_COMMAND", ""))
    if not match:
        raise ValueError("Only deploy <commit-sha> <archive-sha256> is permitted")
    sha, expected_digest = match.groups()
    with (INCOMING / "upload.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        temporary = None
        final = INCOMING / f"{sha}.tar.gz"
        try:
            with tempfile.NamedTemporaryFile(dir=INCOMING, delete=False) as archive:
                temporary = Path(archive.name)
                receive(sys.stdin.fileno(), archive, expected_digest)
            os.replace(temporary, final)
            temporary = None
            subprocess.run(
                ["sudo", "-n", "/opt/trustmed/bin/activate-upload.py", sha, expected_digest],
                check=True,
            )
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
            final.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Deployment rejected: {error}") from None
