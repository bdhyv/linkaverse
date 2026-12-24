"""Byte-for-byte verification of pinned, public versification standards."""

from __future__ import annotations

import hashlib
import tempfile
import urllib.request
from pathlib import Path


def verified_bytes(url: str, path: Path | None, digest: str, *, offline: bool) -> bytes:
    cached = path is not None and path.exists()
    if cached:
        raw = path.read_bytes()
    else:
        if offline:
            raise ValueError(f"missing offline input {path or url}; populate the cache first")
        with urllib.request.urlopen(url, timeout=60) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path if cached else url}: checksum mismatch; "
                         "inspect the input or use a fresh --cache-dir")
    if not cached and path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Readers should never see a partially populated cache entry.
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            staged = Path(tmp) / path.name
            staged.write_bytes(raw)
            staged.replace(path)
    return raw
