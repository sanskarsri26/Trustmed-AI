"""File and environment fingerprints shared by offline benchmark runners."""

import hashlib
import platform
from importlib.metadata import PackageNotFoundError, version


def file_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_versions():
    packages = ("trustmed-ai", "pydantic", "numpy", "sentence-transformers", "torch")
    installed = {}
    for package in packages:
        try:
            installed[package] = version(package)
        except PackageNotFoundError:
            installed[package] = None
    return {"python": platform.python_version(), "packages": installed}
