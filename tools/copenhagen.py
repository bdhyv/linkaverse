"""Verified structural inputs shared by scheme compilation and upstream audits."""

from __future__ import annotations

import json
from pathlib import Path

if __package__:
    from .standard_inputs import verified_bytes
else:
    from standard_inputs import verified_bytes

REVISION = "519af776ab65d89a51e37f750779250f940459ef"
DIRECTORY = "versification-mappings/standard-mappings"
SOURCE = f"https://github.com/nida-institute/versification/blob/{REVISION}/{DIRECTORY}"
RAW = f"https://raw.githubusercontent.com/nida-institute/versification/{REVISION}/{DIRECTORY}"
SHA256 = {
    "org": "3b8e065fb592100265ff9ebcea71f5376927fa03c085844f3058d463a2e9cac7",
    "eng": "5162023f8e0604fce96a49d7fb8cea73ef699928846d10d62210bd4882e81338",
    "lxx": "90d980f784512aea00af48646c337b1f7cb97bae3023a9223155369034e466f2",
    "vul": "e09ea002e89aa86cdfbdd4cb69b1ff2c75070801e0648c37aef580d4fc8d06a0",
    "rsc": "c4a8ce2551d4f47bd56cafcf16c5b9169997937e2161e98d1af189a1b85a5d69",
    "rso": "93fbb63369c22022a932acbf562961f1f53998f1edf7140bf4ccb859ad0f3a95",
    "ethiopian_custom": "353383cc407d51f8c79d7ddaf80301af79bb354c70d3780922a06733794b3898",
}


def fetch_scheme(name: str, cache_dir: Path | None, *, offline: bool = False) -> dict:
    """Never replace a mismatching local file, or cache unverified responses."""
    if name not in SHA256:
        raise ValueError(f"unknown Copenhagen scheme {name!r}")
    path = cache_dir / f"{name}.json" if cache_dir is not None else None
    return json.loads(verified_bytes(f"{RAW}/{name}.json", path, SHA256[name], offline=offline))
