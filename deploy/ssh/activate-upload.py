#!/usr/bin/env python3
"""Copy a deployment upload into the root-owned store before activation."""

import hashlib
import hmac
import os
import pwd
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

INCOMING = Path("/var/lib/trustmed-deploy/incoming")
STORE = Path("/opt/trustmed/upload-store")


def main():
    if (
        os.geteuid() != 0
        or len(sys.argv) != 3
        or not re.fullmatch(r"[0-9a-f]{40}", sys.argv[1])
        or not re.fullmatch(r"[0-9a-f]{64}", sys.argv[2])
    ):
        raise ValueError("Expected a commit SHA and archive SHA-256")
    sha, expected_digest = sys.argv[1:]
    source = INCOMING / f"{sha}.tar.gz"
    descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    temporary = None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != pwd.getpwnam("trustmed-deploy").pw_uid
            or info.st_mode & 0o022
            or not 0 < info.st_size <= 16 * 1024 * 1024
        ):
            raise ValueError("Upload ownership, permissions or size is invalid")
        store = STORE
        digest = hashlib.sha256()
        total = 0
        with os.fdopen(descriptor, "rb") as incoming:
            descriptor = None
            with tempfile.NamedTemporaryFile(dir=store, delete=False) as staged:
                temporary = Path(staged.name)
                while chunk := incoming.read(65536):
                    total += len(chunk)
                    if total > 16 * 1024 * 1024:
                        raise ValueError("Upload grew beyond its limit")
                    digest.update(chunk)
                    staged.write(chunk)
        if not hmac.compare_digest(digest.hexdigest(), expected_digest):
            raise ValueError("Staged archive checksum mismatch")
        archive = store / f"{sha}-{expected_digest}.tar.gz"
        os.replace(temporary, archive)
        temporary = None
        subprocess.run(["/opt/trustmed/bin/activate-release.sh", str(archive), sha], check=True)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Deployment rejected: {error}") from None
