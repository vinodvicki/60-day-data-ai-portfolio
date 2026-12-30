"""Headless app smoke: tables load, scorer bounded and monotone."""

from __future__ import annotations

from src import app, features


def test_app_tables_and_scorer() -> None:
    tables = app.load_tables()
    assert set(tables) == set(app.TABLES)
    source = app.load_source()
    meta = source["model_meta"]
    summary = tables["feature_summary"].set_index("feature")
    inputs = {f: float(summary.loc[f, "median"]) for f in features.PRIMARY_FEATURES}
    platt = meta["platt_parameters"]["logistic"]
    base, contributions = app.score_customer(
        inputs,
        tables["logistic_coefficients"],
        float(meta["logistic_intercept"]),
        float(platt["a"]),
        float(platt["b"]),
    )
    assert 0.0 <= base <= 1.0
    assert len(contributions) == 11
    complaining = dict(inputs, complains=1.0)
    higher, _ = app.score_customer(
        complaining,
        tables["logistic_coefficients"],
        float(meta["logistic_intercept"]),
        float(platt["a"]),
        float(platt["b"]),
    )
    # Complains has a positive coefficient: score must not decrease.
    assert higher >= base
