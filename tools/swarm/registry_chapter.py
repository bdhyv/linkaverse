"""Resolve a triage coordinate to a text-free, edition-specific pilot input."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/swarm"))
sys.path.insert(0, str(ROOT / "tools/yvp"))

import triage
from index_audit import edition_id, profile_table, scheme_maxima


def edition_structure(profile, base):
    return {
        "maxVerses": profile_table(profile, base["maxVerses"]),
        "bridges": profile.get("bridges", []),
        "skippedVerses": [o["ref"] for o in profile.get("omissions", [])],
    }


def load_chapter(pid, book, chapter, expected_signature=None):
    if not re.fullmatch(r"yvp-[1-9][0-9]*-[a-z0-9_-]+", pid):
        raise ValueError("Expected a registered YVP profile ID")
    path = ROOT / "registry/profiles" / f"{pid}.json"
    profile = json.loads(path.read_text(encoding="utf-8"))
    if profile["id"] != pid:
        raise ValueError("Registry profile ID mismatch")
    bid = edition_id(profile)
    sid = profile["baseScheme"]
    base = {"id": sid, "maxVerses": scheme_maxima(sid)}
    structure = edition_structure(profile, base)
    key = pid, book, chapter
    disputed = triage.load_disputes(ROOT / "data/disputes").get(key, set())
    signals = triage.chapter_signals(profile, base, {(book, chapter): disputed})
    evidence = next((item for coord, item, _ in signals if coord == (book, chapter)), None)
    if evidence is None:
        raise ValueError("No registry review signal for this chapter; use --structure for a manual pilot")
    signature = triage.signature(evidence)
    if expected_signature is not None and expected_signature != signature:
        raise ValueError("Stale chapter signature; refresh the triage worklist")
    route = triage.route({"evidence": evidence, "disputedSources": disputed})
    ledger = json.loads((ROOT / "data/yvp/verified-chapters.json").read_text(encoding="utf-8"))
    reviewed = triage.review_index(ledger, ROOT).get(key) == signature and not disputed
    context = {
        "profile": pid, "targetBibleId": bid, "book": book, "chapter": chapter,
        "baseScheme": sid, "chapterSignature": signature, "route": route,
        "reviewed": reviewed, "profileMaximum": evidence["profileMaximum"],
        "baseMaximum": evidence["baseMaximum"],
    }
    return structure, base, context
