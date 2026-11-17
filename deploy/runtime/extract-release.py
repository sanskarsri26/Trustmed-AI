#!/usr/bin/env python3
"""Unpack a bounded source release without links or paths outside its directory."""

import shutil
import sys
import tarfile
from pathlib import Path, PurePosixPath

ROOTS = {
    "pyproject.toml",
    "alembic.ini",
    "docker-compose.yml",
    "src",
    "scripts",
    "configs",
    "alembic",
    "deploy",
    "frontend",
}
FORBIDDEN = {".git", ".local", "__pycache__", "node_modules", ".venv", "venv"}
MAX_FILES = 20000
MAX_BYTES = 256 * 1024 * 1024


def extract(archive, destination):
    if not destination.is_dir() or destination.is_symlink() or any(destination.iterdir()):
        raise ValueError("Destination must be an empty directory")
    with tarfile.open(archive, "r:gz") as source:
        members = []
        paths = set()
        total = 0
        for member in source:
            name = PurePosixPath(member.name)
            parts = name.parts
            if not parts and member.isdir():
                continue
            if (
                not parts
                or name.is_absolute()
                or "\\" in member.name
                or ".." in parts
                or parts[0] not in ROOTS
                or any(part in FORBIDDEN or part.startswith(".env") for part in parts)
                or name.suffix.casefold() in {".pem", ".key", ".p12", ".pfx"}
                or (parts[0] == "frontend" and len(parts) > 1 and parts[1] != "dist")
            ):
                raise ValueError("Archive contains an unsupported path")
            if not member.isfile() and not member.isdir():
                raise ValueError("Archive links and special files are not supported")
            if member.size < 0:
                raise ValueError("Archive contains an invalid file size")
            normalized = name.as_posix()
            if normalized in paths:
                raise ValueError("Archive contains a duplicate path")
            paths.add(normalized)
            total += member.size
            if len(paths) > MAX_FILES or total > MAX_BYTES:
                raise ValueError("Archive exceeds the release size limit")
            members.append((member, parts))
        for member, parts in members:
            target = destination.joinpath(*parts)
            if member.isdir():
                target.mkdir(mode=0o755, parents=True, exist_ok=True)
            else:
                target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                with source.extractfile(member) as incoming, target.open("xb") as outgoing:
                    shutil.copyfileobj(incoming, outgoing)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)
        for directory in destination.rglob("*"):
            if directory.is_dir():
                directory.chmod(0o755)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: extract-release.py <release.tar.gz> <empty-directory>")
    try:
        extract(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError, tarfile.TarError) as error:
        raise SystemExit(f"Release extraction failed: {error}") from None
