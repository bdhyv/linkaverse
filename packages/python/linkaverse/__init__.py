"""Linkaverse reference resolver (zero external dependencies)."""

from .model import (
    FallbackAnchor,
    Hop,
    MappingRule,
    Omission,
    ResolutionResult,
    Scheme,
    TranslationProfile,
    VersePoint,
    VerseSpan,
)
from .link import PassageLink, parse_link_dict, parse_link_uri
from .ref import format_point, format_span, parse_point, parse_span
from .resolver import LinkaverseEngine

__all__ = [
    "FallbackAnchor",
    "Hop",
    "LinkaverseEngine",
    "MappingRule",
    "Omission",
    "PassageLink",
    "ResolutionResult",
    "Scheme",
    "TranslationProfile",
    "VersePoint",
    "VerseSpan",
    "format_point",
    "format_span",
    "parse_link_dict",
    "parse_link_uri",
    "parse_point",
    "parse_span",
]
