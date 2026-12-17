"""Day 40 Streamlit dashboard: Germany electricity consumption forecast."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def main() -> None:
    st.set_page_config(page_title="Electricity Consumption Forecast", layout="wide")
    st.title("Electricity Consumption Forecast — Germany")
    st.caption(
        "SMARD (Bundesnetzagentur) filter 410, DE total load, CC BY 4.0. "
        "Calendar seasonality only — no weather. A planning baseline, "
        "not a grid-operation tool."
    )
    daily = load("daily_load.csv")
    forecast = load("forecast_28d.csv")
    metrics = load("backtest_metrics.csv")
    daily["date"] = pd.to_datetime(daily["date"])
    forecast["date"] = pd.to_datetime(forecast["date"])

    peak_row = forecast.loc[forecast["peak_forecast"].idxmax()]
    pooled = metrics[metrics["band"] == "all"]
    best_total = pooled[pooled["series"] == "daily_total"].nsmallest(1, "wape_pct")
    cols = st.columns(4)
    cols[0].metric(
        "History",
        f"{len(daily):,} days",
        f"{daily['date'].min().date()} to {daily['date'].max().date()}",
    )
    cols[1].metric(
        "Forecast peak",
        f"{peak_row['peak_forecast'] / 1000:.1f} GW",
        f"{peak_row['date'].date()} ~"
        f"{int(peak_row['expected_peak_hour_local']):02d}:00 Berlin",
    )
    cols[2].metric(
        "Best total model",
        str(best_total["model"].iloc[0]),
        f"WAPE {best_total['wape_pct'].iloc[0]:.2f}%",
    )
    cols[3].metric(
        "Mean daily total",
        f"{daily['total_mwh'].mean() / 1000:,.0f} GWh",
        f"mean peak {daily['peak_mw'].mean() / 1000:.1f} GW",
    )

    horizon = st.slider("Forecast horizon shown (days)", 7, 28, 28)
    shown = forecast.head(horizon)
    series = st.radio(
        "Series", ["Daily total (GWh)", "Daily peak (GW)"], horizontal=True
    )
    if series.startswith("Daily total"):
        hist_y, fc, lo, hi, scale = (
            daily["total_mwh"],
            shown["total_forecast"],
            shown["total_lo80"],
            shown["total_hi80"],
            1000,
        )
    else:
        hist_y, fc, lo, hi, scale = (
            daily["peak_mw"],
            shown["peak_forecast"],
            shown["peak_lo80"],
            shown["peak_hi80"],
            1000,
        )
    fig = go.Figure()
    fig.add_scatter(
        x=daily["date"].tail(365),
        y=hist_y.tail(365) / scale,
        name="Actual (last 365 days)",
        line={"width": 1},
    )
    fig.add_scatter(
        x=shown["date"],
        y=hi / scale,
        name="80% upper",
        line={"width": 0},
        showlegend=False,
    )
    fig.add_scatter(
        x=shown["date"],
        y=lo / scale,
        name="80% interval",
        fill="tonexty",
        line={"width": 0},
    )
    fig.add_scatter(
        x=shown["date"],
        y=fc / scale,
        name="Forecast",
        line={"width": 2.5, "color": "#C44E52"},
    )
    fig.update_layout(height=460, margin={"t": 30, "b": 30})
    st.plotly_chart(fig, width="stretch")

    st.subheader("Backtest accuracy (26 rolling origins, horizon 28 days)")
    st.dataframe(
        pooled[
            ["series", "model", "mae", "rmse", "mape_pct", "wape_pct", "bias"]
        ].round(2),
        width="stretch",
    )
    st.subheader("28-day forecast")
    table = forecast[
        [
            "date",
            "total_forecast",
            "total_lo80",
            "total_hi80",
            "peak_forecast",
            "peak_lo80",
            "peak_hi80",
            "expected_peak_hour_local",
        ]
    ].copy()
    table["date"] = table["date"].dt.date
    st.dataframe(table.round(1), width="stretch")
    st.warning(
        "Caveats: national aggregate load; no temperature or weather "
        "inputs; movable holidays (Easter, Pentecost) are not modelled; "
        "intervals come from backtest residuals and are not guarantees."
    )


if __name__ == "__main__":
    main()
