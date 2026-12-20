"""Dashboard scoring smoke tests (no server needed here)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_score_email_phishing_above_legitimate() -> None:
    from src.app import score_email

    phish_score, threshold, table = score_email(
        "Urgent: verify your account now",
        "Dear customer, your account has been suspended. Verify your "
        "password immediately or it will be deactivated today.",
    )
    calm_score, _, _ = score_email(
        "Re: patch review",
        "On Tuesday, the list wrote about the kernel patch. "
        "The diff looks good to me, thanks for the review.",
    )
    assert phish_score > threshold > calm_score
    assert not table.empty


def test_dashboard_assets_exist() -> None:
    assert (ROOT / "screenshots" / "dashboard.png").stat().st_size > 20_000
    assert (ROOT / "data" / "processed" / "model_vocab.csv").exists()
