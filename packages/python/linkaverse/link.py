"""Linkaverse v1 passage link URI and JSON request codec (spec/link-format.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, unquote

from .ref import parse_span

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PERCENT_ESCAPE_RE = re.compile(r"%[0-9A-Fa-f]{2}")
BAD_PERCENT_RE = re.compile(r"%(?![0-9A-Fa-f]{2})")


@dataclass(frozen=True)
class PassageLink:
    """Versioned portable Linkaverse passage link (spec/link-format.md v1)."""

    source: str
    source_ref: str
    target: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        if self.version != 1:
            raise ValueError(f"Unsupported link version: {self.version!r}")
        if not isinstance(self.source, str) or not ID_RE.fullmatch(self.source):
            raise ValueError(f"Invalid source ID: {self.source!r}")
        if not isinstance(self.source_ref, str):
            raise ValueError("sourceRef must be a string")
        normalized = parse_span(self.source_ref).format()
        if normalized != self.source_ref:
            raise ValueError(
                f"sourceRef must be normalized (expected {normalized!r}, got {self.source_ref!r})"
            )
        if self.target is not None:
            if not isinstance(self.target, str) or not ID_RE.fullmatch(self.target):
                raise ValueError(f"Invalid target ID: {self.target!r}")

    def to_uri(self) -> str:
        """Encode as canonical RFC 3986 linkaverse:v1/<source>/<sourceRef>[?target=<target>]."""
        src = quote(self.source, safe="-._~")
        ref = quote(self.source_ref, safe="-._~")
        base = f"linkaverse:v1/{src}/{ref}"
        if self.target is not None:
            dst = quote(self.target, safe="-._~")
            return f"{base}?target={dst}"
        return base

    def to_dict(self) -> dict[str, Any]:
        """Serialize as the equivalent v1 JSON request object."""
        out: dict[str, Any] = {
            "version": self.version,
            "source": self.source,
            "sourceRef": self.source_ref,
        }
        if self.target is not None:
            out["target"] = self.target
        return out


def _decode_component(raw: str, label: str) -> str:
    if BAD_PERCENT_RE.search(raw):
        raise ValueError(f"Malformed percent-escape in {label}")
    try:
        return unquote(raw, errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Invalid UTF-8 percent-encoding in {label}") from exc


def parse_link_uri(uri: str) -> PassageLink:
    """Strictly parse a linkaverse:v1 URI according to spec/link-format.md."""
    if not isinstance(uri, str) or not uri:
        raise ValueError("URI must be a non-empty string")
    if "#" in uri:
        raise ValueError("Fragment identifiers are not allowed in linkaverse v1 URIs")

    colon_idx = uri.find(":")
    if colon_idx <= 0:
        raise ValueError("Missing URI scheme")
    scheme = uri[:colon_idx]
    if scheme.lower() != "linkaverse":
        raise ValueError(f"Unsupported URI scheme: {scheme!r}")

    rest = uri[colon_idx + 1 :]
    if rest.startswith("//"):
        raise ValueError("Authority component is not allowed in linkaverse v1 URIs")

    if "?" in rest:
        path_part, query_part = rest.split("?", 1)
    else:
        path_part, query_part = rest, None

    segments = path_part.split("/")
    if len(segments) != 3:
        raise ValueError("Expected linkaverse:v1/<source>/<sourceRef>")
    ver_seg, raw_source, raw_ref = segments
    if ver_seg != "v1":
        raise ValueError(f"Unsupported link version segment: {ver_seg!r}")

    source = _decode_component(raw_source, "source")
    source_ref = _decode_component(raw_ref, "sourceRef")

    target: str | None = None
    if query_part is not None:
        if not query_part:
            raise ValueError("Empty query string is not allowed")
        params = query_part.split("&")
        seen_keys: set[str] = set()
        for pair in params:
            if "=" not in pair:
                raise ValueError(f"Malformed query parameter: {pair!r}")
            raw_k, raw_v = pair.split("=", 1)
            key = _decode_component(raw_k, "query key")
            if key != "target":
                raise ValueError(f"Unknown query parameter: {key!r}")
            if key in seen_keys:
                raise ValueError("Repeated query parameter: 'target'")
            seen_keys.add(key)
            val = _decode_component(raw_v, "target")
            if not val:
                raise ValueError("Target query parameter must not be empty")
            target = val

    return PassageLink(source=source, source_ref=source_ref, target=target, version=1)


def parse_link_dict(data: dict[str, Any]) -> PassageLink:
    """Strictly parse a v1 JSON passage link request object."""
    if not isinstance(data, dict):
        raise ValueError("Link payload must be a JSON object")
    allowed = {"version", "source", "sourceRef", "target"}
    unknown = set(data.keys()) - allowed
    if unknown:
        raise ValueError(f"Unknown link field(s): {sorted(unknown)}")
    for req in ("version", "source", "sourceRef"):
        if req not in data:
            raise ValueError(f"Missing required field: {req!r}")
    version = data["version"]
    if isinstance(version, bool) or version != 1:
        raise ValueError(f"Unsupported version: {version!r}")
    target: str | None = None
    if "target" in data:
        if data["target"] is None or data["target"] == "":
            raise ValueError("Target must be omitted rather than null or empty")
        target = data["target"]
    return PassageLink(
        source=data["source"],
        source_ref=data["sourceRef"],
        target=target,
        version=1,
    )
