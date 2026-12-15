"""SQL Q1-Q6 over the processed CSVs (stdlib sqlite3, in-memory).

Each query has a pandas twin cross-checked in tests/test_sql.py
(counts exact, money tolerance 1e-6 relative). Plan §5.1.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

try:
    from src.diagnostics import regression_metrics
except ImportError:  # pragma: no cover - direct src/ execution fallback
    from diagnostics import regression_metrics  # type: ignore[no-redef]

TABLES = ("model_comparison", "error_by_band", "oof_predictions", "subgroup_error")


def load_database(processed_dir: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    for table in TABLES:
        frame = pd.read_csv(processed_dir / f"{table}.csv")
        frame.to_sql(table, connection, index=False)
    return connection


def winner_name(processed_dir: Path) -> str:
    comparison = pd.read_csv(processed_dir / "model_comparison.csv")
    winners = comparison[comparison["is_winner"].astype(str) == "True"]
    return str(winners.iloc[0]["model"])


def _query(
    connection: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()
) -> pd.DataFrame:
    return pd.read_sql_query(sql, connection, params=params)


def q1_model_ranking(connection: sqlite3.Connection) -> pd.DataFrame:
    """Model ranking by overall OOF MAE (RANK window)."""
    return _query(
        connection,
        """
        SELECT RANK() OVER (ORDER BY mae_usd) AS mae_rank, model, role,
               target_transform, mae_usd, mape_pct, within_20_pct
        FROM model_comparison ORDER BY mae_usd
        """,
    )


def q2_winner_by_band(connection: sqlite3.Connection, winner: str) -> pd.DataFrame:
    """Winner MAE + median APE by price band, with band n and share."""
    return _query(
        connection,
        """
        SELECT price_band, n, share_pct, mae_usd, median_ape_pct, bias_usd
        FROM error_by_band WHERE model = ?
        ORDER BY band_low_usd
        """,
        (winner,),
    )


def q3_winner_vs_sqft_by_band(
    connection: sqlite3.Connection, winner: str
) -> pd.DataFrame:
    """Winner vs $/sq-ft baseline MAE improvement per band (self-join)."""
    return _query(
        connection,
        """
        SELECT w.price_band, w.n, w.mae_usd AS winner_mae_usd,
               b.mae_usd AS sqft_mae_usd,
               b.mae_usd - w.mae_usd AS improvement_usd,
               (b.mae_usd - w.mae_usd) / b.mae_usd * 100.0 AS improvement_pct
        FROM error_by_band w
        JOIN error_by_band b ON b.price_band = w.price_band
        WHERE w.model = ? AND b.model = 'sqft_baseline'
        ORDER BY w.band_low_usd
        """,
        (winner,),
    )


def q4_neighbourhood_error(connection: sqlite3.Connection) -> pd.DataFrame:
    """Neighbourhood winner error, n >= 30, worst 10 by median APE."""
    return _query(
        connection,
        """
        WITH ranked AS (
            SELECT neighborhood, actual_price_usd, abs_error_winner_usd,
                   residual_winner_usd, ape_winner_pct,
                   ROW_NUMBER() OVER (
                       PARTITION BY neighborhood ORDER BY ape_winner_pct
                   ) AS rn_ape,
                   ROW_NUMBER() OVER (
                       PARTITION BY neighborhood ORDER BY actual_price_usd
                   ) AS rn_price,
                   COUNT(*) OVER (PARTITION BY neighborhood) AS n
            FROM oof_predictions
        )
        SELECT neighborhood, MAX(n) AS n,
               AVG(CASE WHEN rn_price IN ((n + 1) / 2, (n + 2) / 2)
                        THEN actual_price_usd END) AS median_actual_usd,
               AVG(abs_error_winner_usd) AS mae_usd,
               AVG(residual_winner_usd) AS bias_usd,
               AVG(CASE WHEN rn_ape IN ((n + 1) / 2, (n + 2) / 2)
                        THEN ape_winner_pct END) AS median_ape_pct
        FROM ranked
        GROUP BY neighborhood HAVING MAX(n) >= 30
        ORDER BY median_ape_pct DESC LIMIT 10
        """,
    )


def q5_largest_errors(connection: sqlite3.Connection) -> pd.DataFrame:
    """Top 15 winner OOF absolute errors."""
    return _query(
        connection,
        """
        SELECT record_index, price_band, actual_price_usd, pred_winner_usd,
               abs_error_winner_usd, ape_winner_pct
        FROM oof_predictions ORDER BY abs_error_winner_usd DESC LIMIT 15
        """,
    )


def q6_sale_condition_error(connection: sqlite3.Connection) -> pd.DataFrame:
    """Subgroup error by sale condition with share of sample (window)."""
    return _query(
        connection,
        """
        SELECT "group" AS sale_condition, n,
               n * 100.0 / SUM(n) OVER () AS share_pct,
               median_actual_usd, mae_usd, median_ape_pct, bias_usd
        FROM subgroup_error WHERE dimension = 'sale_condition'
        ORDER BY n DESC
        """,
    )


def run_all(processed_dir: Path) -> dict[str, pd.DataFrame]:
    connection = load_database(processed_dir)
    winner = winner_name(processed_dir)
    try:
        return {
            "q1": q1_model_ranking(connection),
            "q2": q2_winner_by_band(connection, winner),
            "q3": q3_winner_vs_sqft_by_band(connection, winner),
            "q4": q4_neighbourhood_error(connection),
            "q5": q5_largest_errors(connection),
            "q6": q6_sale_condition_error(connection),
        }
    finally:
        connection.close()


# --- Pandas twins (same definitions, via diagnostics where applicable) ------


def pandas_twins(processed_dir: Path) -> dict[str, pd.DataFrame]:
    comparison = pd.read_csv(processed_dir / "model_comparison.csv")
    bands = pd.read_csv(processed_dir / "error_by_band.csv")
    oof = pd.read_csv(processed_dir / "oof_predictions.csv")
    subgroup = pd.read_csv(processed_dir / "subgroup_error.csv")
    winner = winner_name(processed_dir)

    q1 = comparison.sort_values("mae_usd").reset_index(drop=True)
    q1.insert(0, "mae_rank", range(1, len(q1) + 1))
    q1 = q1[
        [
            "mae_rank",
            "model",
            "role",
            "target_transform",
            "mae_usd",
            "mape_pct",
            "within_20_pct",
        ]
    ]

    winner_bands = bands[bands["model"] == winner].sort_values("band_low_usd")
    q2 = winner_bands[
        ["price_band", "n", "share_pct", "mae_usd", "median_ape_pct", "bias_usd"]
    ].reset_index(drop=True)

    sqft = bands[bands["model"] == "sqft_baseline"].set_index("price_band")
    q3 = pd.DataFrame(
        {
            "price_band": winner_bands["price_band"].to_numpy(),
            "n": winner_bands["n"].to_numpy(),
            "winner_mae_usd": winner_bands["mae_usd"].to_numpy(),
            "sqft_mae_usd": [
                float(sqft.loc[b, "mae_usd"]) for b in winner_bands["price_band"]
            ],
        }
    )
    q3["improvement_usd"] = q3["sqft_mae_usd"] - q3["winner_mae_usd"]
    q3["improvement_pct"] = q3["improvement_usd"] / q3["sqft_mae_usd"] * 100.0

    neighbourhood_rows = []
    for name, group in oof.groupby("neighborhood"):
        if len(group) < 30:
            continue
        metrics = regression_metrics(
            group["actual_price_usd"].to_numpy(dtype=float),
            group["pred_winner_usd"].to_numpy(dtype=float),
        )
        neighbourhood_rows.append(
            {
                "neighborhood": name,
                "n": len(group),
                "median_actual_usd": metrics["median_actual_usd"],
                "mae_usd": metrics["mae_usd"],
                "bias_usd": metrics["bias_usd"],
                "median_ape_pct": metrics["median_ape_pct"],
            }
        )
    q4 = (
        pd.DataFrame(neighbourhood_rows)
        .sort_values("median_ape_pct", ascending=False)
        .head(10)
        .reset_index(drop=True)
    )

    q5 = oof.nlargest(15, "abs_error_winner_usd")[
        [
            "record_index",
            "price_band",
            "actual_price_usd",
            "pred_winner_usd",
            "abs_error_winner_usd",
            "ape_winner_pct",
        ]
    ].reset_index(drop=True)

    condition = subgroup[subgroup["dimension"] == "sale_condition"].copy()
    condition["share_pct"] = condition["n"] / condition["n"].sum() * 100.0
    q6 = (
        condition.sort_values("n", ascending=False)
        .rename(columns={"group": "sale_condition"})[
            [
                "sale_condition",
                "n",
                "share_pct",
                "median_actual_usd",
                "mae_usd",
                "median_ape_pct",
                "bias_usd",
            ]
        ]
        .reset_index(drop=True)
    )

    return {"q1": q1, "q2": q2, "q3": q3, "q4": q4, "q5": q5, "q6": q6}
