"""Offline rebuild reproduces processed CSVs byte-identically."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


def _hashes() -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(PROCESSED.glob("*.csv"))
    }


def test_offline_rebuild_byte_identical() -> None:
    before = _hashes()
    source_before = (ROOT / "data" / "data_source.json").read_bytes()
    result = subprocess.run(
        [sys.executable, "src/data_pipeline.py", "--offline"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert _hashes() == before
    assert (ROOT / "data" / "data_source.json").read_bytes() == source_before
