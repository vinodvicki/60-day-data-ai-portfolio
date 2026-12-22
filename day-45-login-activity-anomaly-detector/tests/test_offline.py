"""Offline rebuild + seed-42 regeneration are byte-identical."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


def _hashes(directory: Path) -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directory.glob("*"))
        if p.is_file()
    }


def test_offline_rebuild_byte_identical() -> None:
    before = _hashes(PROCESSED)
    source_before = (ROOT / "data" / "data_source.json").read_bytes()
    result = subprocess.run(
        [sys.executable, "src/data_pipeline.py", "--offline"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert _hashes(PROCESSED) == before
    assert (ROOT / "data" / "data_source.json").read_bytes() == source_before


def test_regeneration_byte_identical_any_hashseed(tmp_path: Path) -> None:
    code = (
        "from pathlib import Path;"
        "from src.data_pipeline import generate_dataset, write_raw;"
        "events, labels, s1_events, s1_labels = generate_dataset();"
        f"write_raw(events, labels, s1_events, s1_labels, raw_dir=Path({str(tmp_path)!r}))"
    )
    env = {**os.environ, "PYTHONHASHSEED": "12345"}
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=600,
        env=env,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert _hashes(tmp_path) == _hashes(RAW)
