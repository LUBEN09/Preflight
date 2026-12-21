# Deterministic SHA-256 helpers for bytes, files and directory trees.

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024

_SKIPPED_DIRS = frozenset({".git"})


def sha256_bytes(data: bytes) -> str:

    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:

    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK_SIZE), b""):
            digest.update(chunk)

    return digest.hexdigest()


def hash_tree(root: Path) -> str:

    entries: list[tuple[str, Path]] = []

    for path in root.rglob("*"):
        relative = path.relative_to(root)

        if path.is_symlink() or not path.is_file():
            continue

        if any(part in _SKIPPED_DIRS for part in relative.parts):
            continue

        entries.append((relative.as_posix(), path))

    entries.sort(key=lambda item: item[0])

    digest = hashlib.sha256()

    for relative_name, path in entries:
        digest.update(relative_name.encode("utf-8"))

        digest.update(b"\0")

        digest.update(sha256_file(path).encode("ascii"))

        digest.update(b"\n")

    return digest.hexdigest()
