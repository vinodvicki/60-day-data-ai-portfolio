"""Day 38 — Property Price Estimation Model (Streamlit).

Caveat banner above the first chart on every tab (plan §6.2): historical
Ames 2006–2010 sample, not a valuation/appraisal. Diagnostics read the
committed processed CSVs; the what-if estimator refits the winner family
deterministically from the committed slim extract (no pickle, no network).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from src import features, model
except ImportError:  # pragma: no cover - streamlit script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import features, model

CAVEAT = (
    "Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the "
    "housing-crisis period; 2010 is a partial year), prices in nominal "
    "dollars of that period. This is a retrospective modelling exercise — "
    "**not a valuation, appraisal, listing-price recommendation, or "
    "lending/tax assessment** for any current property. No prediction here "
    "is a 2026 price; nothing is inflation-adjusted."
)
LICENCE = (
    "Source: Ames Housing data, Ames (Iowa) Assessor's Office, compiled by "
    "Dean De Cock (2011), *Journal of Statistics Education* 19(3), via "
    "jse.amstat.org. The Journal of Statistics Education data archive "
    "requires contributors to make data freely available to all; no "
    "Creative Commons or public-domain licence is stated for this dataset, "
    "and none is claimed here. No endorsement by JSE, the ASA, Dean De Cock "
    "or the Ames Assessor's Office is implied. The committed extract drops "
    "the `Order` and `PID` identifier columns (see `data/README.md`)."
)
MODEL_LABELS = {
    "median_baseline": "Median baseline",
    "sqft_baseline": "$/sq-ft baseline",
    "ridge": "Ridge (log target)",
    "random_forest": "RandomForest (log target)",
    "hist_gradient_boosting": "HistGradientBoosting (log target)",
    "hgb_raw": "HistGradientBoosting (raw $ comparator)",
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(project_root() / "data" / "processed" / name)


@st.cache_data
def load_primary() -> pd.DataFrame:
    raw = features.load_slim(project_root() / "data" / "raw" / "ames_housing_slim.txt")
    cleaned, _ = features.clean_frame(raw)
    return cleaned[cleaned["gr_liv_area"] <= features.OUTLIER_GR_LIV_AREA].reset_index(
        drop=True
    )


@st.cache_resource
def fitted_winner(winner: str) -> Any:
    return model.fit_final(load_primary(), winner)


def winner_name(comparison: pd.DataFrame) -> str:
    return str(
        comparison[comparison["is_winner"].astype(str) == "True"].iloc[0]["model"]
    )


def caveat_banner() -> None:
    st.warning(CAVEAT)


def overview_tab(comparison: pd.DataFrame, oof: pd.DataFrame) -> None:
    caveat_banner()
    winner = winner_name(comparison)
    row = comparison[comparison["model"] == winner].iloc[0]
    cols = st.columns(6)
    cols[0].metric("Winner model", MODEL_LABELS[winner].replace(" target", ""))
    cols[1].metric("OOF MAE", f"${row['mae_usd']:,.0f}")
    cols[2].metric("Median APE", f"{row['median_ape_pct']:.1f}%")
    cols[3].metric("Within ±20%", f"{row['within_20_pct']:.1f}%")
    cols[4].metric("Primary n", f"{int(row['n']):,}")
    cols[5].metric("Sample median", f"${oof['actual_price_usd'].median():,.0f}")
    st.caption(
        "Sample median is the nominal 2006–2010 sale price. "
        "5-fold shuffled seed-42 out-of-fold predictions."
    )
    fig = px.scatter(
        oof,
        x="actual_price_usd",
        y="pred_winner_usd",
        color="price_band",
        category_orders={"price_band": list(features.BAND_LABELS)},
        labels={
            "actual_price_usd": "Actual sale price ($)",
            "pred_winner_usd": "OOF predicted price ($)",
            "price_band": "Price band",
        },
        title="Actual vs out-of-fold predicted price, by actual price band",
        opacity=0.55,
    )
    limit = float(max(oof["actual_price_usd"].max(), oof["pred_winner_usd"].max()))
    fig.add_shape(type="line", x0=0, y0=0, x1=limit, y1=limit, line={"color": "black"})
    st.plotly_chart(fig, width="stretch")
    counts = oof["price_band"].value_counts()
    st.dataframe(
        pd.DataFrame(
            {
                "price_band": list(features.BAND_LABELS),
                "n": [int(counts[b]) for b in features.BAND_LABELS],
            }
        ),
        width="stretch",
    )
    display = comparison.assign(model=comparison["model"].map(MODEL_LABELS)).rename(
        columns={
            "model": "Model",
            "mae_usd": "MAE ($)",
            "rmse_usd": "RMSE ($)",
            "mape_pct": "MAPE (%)",
            "median_ape_pct": "Median APE (%)",
            "bias_usd": "Bias ($)",
            "within_20_pct": "Within ±20% (%)",
            "r2": "R²",
            "rmsle": "RMSLE",
        }
    )[
        [
            "Model",
            "MAE ($)",
            "RMSE ($)",
            "MAPE (%)",
            "Median APE (%)",
            "Bias ($)",
            "Within ±20% (%)",
            "R²",
            "RMSLE",
        ]
    ]
    st.dataframe(display.round(2), width="stretch", hide_index=True)


def error_by_band_tab(bands: pd.DataFrame, comparison: pd.DataFrame) -> None:
    caveat_banner()
    st.info(
        "Regression to the mean: banding by actual price mechanically "
        "over-predicts the bottom band and under-predicts the top band. "
        "Compare models on identical bands; never claim the model is "
        "'biased against' a tier from band bias alone."
    )
    options = list(comparison["model"])
    selected = st.selectbox(
        "Model",
        options,
        index=options.index(winner_name(comparison)),
        format_func=lambda name: MODEL_LABELS.get(str(name), str(name)),
    )
    sub = bands[bands["model"] == selected].copy()
    sub["price_band"] = pd.Categorical(
        sub["price_band"], categories=list(features.BAND_LABELS), ordered=True
    )
    sub = sub.sort_values("price_band")
    st.dataframe(sub, width="stretch")
    left, right = st.columns(2)
    left.plotly_chart(
        px.bar(
            sub,
            x="price_band",
            y="mae_usd",
            title="MAE ($) by price band",
            labels={"mae_usd": "MAE ($)", "price_band": "Band"},
        ),
        width="stretch",
    )
    right.plotly_chart(
        px.bar(
            sub,
            x="price_band",
            y="median_ape_pct",
            title="Median APE (%) by price band",
            labels={"median_ape_pct": "Median APE (%)", "price_band": "Band"},
        ),
        width="stretch",
    )
    st.caption(
        "Dollar MAE rises with band even at constant % error; MAPE is "
        "asymmetric and inflates at low prices, so it is paired with "
        "median APE and MAE. n is shown in the table for every band."
    )


def diagnostics_tab(
    oof: pd.DataFrame,
    subgroup: pd.DataFrame,
    sensitivity: pd.DataFrame,
    importance: pd.DataFrame,
) -> None:
    caveat_banner()
    residuals = oof.assign(
        residual_pct=(oof["pred_winner_usd"] - oof["actual_price_usd"])
        / oof["actual_price_usd"]
        * 100.0
    )
    fig = px.scatter(
        residuals,
        x="actual_price_usd",
        y="residual_pct",
        color="price_band",
        category_orders={"price_band": list(features.BAND_LABELS)},
        labels={
            "actual_price_usd": "Actual sale price ($)",
            "residual_pct": "Residual % (predicted − actual) / actual",
            "price_band": "Price band",
        },
        title="Winner OOF residuals vs actual price",
        opacity=0.5,
    )
    fig.add_hline(y=0)
    st.plotly_chart(fig, width="stretch")
    st.subheader("Subgroup error (winner OOF)")
    st.caption(
        "Small groups (AdjLand n=12, Alloca n=24) are unstable; n is shown "
        "for every group."
    )
    st.dataframe(subgroup, width="stretch")
    st.subheader("Sensitivity: harder generalisation")
    st.dataframe(sensitivity, width="stretch")
    st.subheader("Permutation importance (top 15)")
    st.caption(
        "Split-based model reliance on a held-out 20%, not causal; "
        "correlated features share/dilute importance."
    )
    top = importance.head(15).iloc[::-1]
    st.plotly_chart(
        px.bar(
            top,
            x="mae_increase_mean_usd",
            y="feature",
            error_x="mae_increase_sd_usd",
            orientation="h",
            title="MAE increase when permuted ($)",
            labels={"mae_increase_mean_usd": "MAE increase ($)", "feature": "Feature"},
        ),
        width="stretch",
    )


def what_if_tab(comparison: pd.DataFrame, predicted_bands: pd.DataFrame) -> None:
    caveat_banner()
    primary = load_primary()
    template, ranges = model.defaults_and_ranges(primary)
    defaults = template.iloc[0]
    st.write(
        "Ten bounded inputs, clamped to the observed primary-sample ranges. "
        "Defaults are the primary-sample median (numeric) / mode "
        "(categorical), labelled as descriptive sample statistics. Every "
        "other feature is held at its median/mode default (listed below); "
        "unusual input combinations were not validated."
    )
    neighbourhoods = sorted(primary["neighborhood"].unique())
    kitchen_options = [
        v for v in ("Ex", "Gd", "TA", "Fa", "Po") if v in set(primary["kitchen_qual"])
    ]
    if "None" in set(primary["kitchen_qual"]):
        kitchen_options.append("None")
    left, right = st.columns(2)
    with left:
        neighborhood = st.selectbox(
            "Neighborhood (Ames only)",
            neighbourhoods,
            index=neighbourhoods.index(str(defaults["neighborhood"])),
        )
        overall_qual = st.slider(
            "Overall quality (assessor rating 1–10, subjective)",
            1,
            10,
            int(defaults["overall_qual"]),
        )
        gr_liv_area = st.number_input(
            "Above-ground living area (sq ft)",
            min_value=float(ranges["gr_liv_area"][0]),
            max_value=float(ranges["gr_liv_area"][1]),
            value=float(defaults["gr_liv_area"]),
        )
        total_bsmt_sf = st.number_input(
            "Total basement area (sq ft)",
            min_value=float(ranges["total_bsmt_sf"][0]),
            max_value=float(ranges["total_bsmt_sf"][1]),
            value=float(defaults["total_bsmt_sf"]),
        )
        lot_area = st.number_input(
            "Lot area (sq ft)",
            min_value=float(ranges["lot_area"][0]),
            max_value=float(ranges["lot_area"][1]),
            value=float(defaults["lot_area"]),
        )
    with right:
        year_built = st.number_input(
            "Year built",
            min_value=int(ranges["year_built"][0]),
            max_value=int(ranges["year_built"][1]),
            value=int(defaults["year_built"]),
            step=1,
        )
        st.caption(
            f"House age at 2010 reference: {max(0, 2010 - int(year_built))} years"
        )
        full_bath = st.number_input(
            "Full bathrooms (above ground)",
            min_value=int(ranges["full_bath"][0]),
            max_value=int(ranges["full_bath"][1]),
            value=int(defaults["full_bath"]),
            step=1,
        )
        half_bath = st.number_input(
            "Half bathrooms (above ground)",
            min_value=int(ranges["half_bath"][0]),
            max_value=int(ranges["half_bath"][1]),
            value=int(defaults["half_bath"]),
            step=1,
        )
        garage_cars = st.number_input(
            "Garage capacity (cars)",
            min_value=int(ranges["garage_cars"][0]),
            max_value=int(ranges["garage_cars"][1]),
            value=int(defaults["garage_cars"]),
            step=1,
        )
        kitchen_qual = st.selectbox(
            "Kitchen quality",
            kitchen_options,
            index=kitchen_options.index(str(defaults["kitchen_qual"])),
        )
    inputs = {
        "neighborhood": neighborhood,
        "overall_qual": float(overall_qual),
        "gr_liv_area": float(gr_liv_area),
        "total_bsmt_sf": float(total_bsmt_sf),
        "lot_area": float(lot_area),
        "year_built": float(year_built),
        "full_bath": float(full_bath),
        "half_bath": float(half_bath),
        "garage_cars": float(garage_cars),
        "kitchen_qual": kitchen_qual,
    }
    result = model.predict_what_if(
        fitted_winner(winner_name(comparison)),
        template,
        inputs,
        ranges,
        predicted_bands,
    )
    st.metric(
        "Estimated 2006–2010 Ames sale price (nominal $)",
        f"${result['estimate_usd']:,.0f}",
    )
    st.write(
        f"Predicted band **{result['predicted_band']}**: historical OOF "
        f"error for homes priced in this band (n={result['band_n']:,}) was "
        f"MAE ${result['band_mae_usd']:,.0f}, median APE "
        f"{result['band_median_ape_pct']:.1f}%, "
        f"{result['band_within_10_pct']:.1f}% within ±10%, "
        f"{result['band_within_20_pct']:.1f}% within ±20%."
    )
    st.write(
        f"Historical OOF actual/predicted ratio interval: "
        f"${result['interval_low_usd']:,.0f} – "
        f"${result['interval_high_usd']:,.0f} "
        "(10th–90th percentile of actual/predicted in this predicted band; "
        "**not a confidence interval**)."
    )
    with st.expander("Fixed features held at median/mode defaults"):
        fixed = pd.DataFrame(
            {
                "feature": list(features.MODEL_FEATURES),
                "default": [str(defaults[name]) for name in features.MODEL_FEATURES],
            }
        )
        st.dataframe(fixed, width="stretch")


def methods_tab() -> None:
    caveat_banner()
    st.markdown("""
### Protocol (frozen before modelling, plan §4)

- **Population:** all sale conditions minus the 5 documented
  `Gr Liv Area > 4000` outliers → n = 2,925. Fixed price bands by actual
  price: <$100k, $100k–<$150k, $150k–<$200k, $200k–<$300k, ≥$300k.
- **Leakage deny-list:** `Order`, `PID`, `SalePrice`, `Sale Type`,
  `Sale Condition`, `Mo Sold`, `Yr Sold`, `Misc Val` are never features.
  76 model features; structural NA is a `"None"` category; numeric
  missing values are training-fold median imputed; every categorical is
  one-hot encoded; all preprocessing is fit on training folds only.
- **Evaluation:** 5-fold shuffled seed-42 out-of-fold predictions; no
  separate holdout, no hyperparameter tuning, no smearing correction.
  Baselines (training-fold median, $/sq-ft) and Ridge / RandomForest /
  HistGradientBoosting on `log1p(SalePrice)`; raw-dollar HGB is a
  comparator excluded from winner selection. Winner = lowest OOF MAE.
- **Back-transform caveat:** `expm1` of a log-space mean estimates a
  median-like quantity and can understate the mean; the band bias table
  is where the reader sees the effect.
- **Sensitivities:** temporal 2010 split, neighbourhood GroupKFold,
  Normal-only refit, include-outliers refit. Random folds flatter the
  error (same-neighbourhood homes in train and test).
- **Importance:** split-based permutation reliance, not causal;
  correlated/part-whole features share importance; Ridge coefficients
  are not interpreted individually.
- Features are assessor records including subjective quality ratings;
  the model prices a property, not a transaction.
        """)
    st.markdown("### Licence and attribution")
    st.markdown(LICENCE)


def main() -> None:
    st.set_page_config(page_title="Day 38 — Property Price Estimation", layout="wide")
    st.title("Property Price Estimation Model — Ames, Iowa (2006–2010)")
    comparison = load_csv("model_comparison.csv")
    oof = load_csv("oof_predictions.csv")
    bands = load_csv("error_by_band.csv")
    subgroup = load_csv("subgroup_error.csv")
    sensitivity = load_csv("sensitivity_results.csv")
    importance = load_csv("permutation_importance.csv")
    predicted_bands = load_csv("predicted_band_summary.csv")
    tabs = st.tabs(
        [
            "Overview",
            "Error by band",
            "Diagnostics",
            "What-if estimator",
            "Methods & caveats",
        ]
    )
    with tabs[0]:
        overview_tab(comparison, oof)
    with tabs[1]:
        error_by_band_tab(bands, comparison)
    with tabs[2]:
        diagnostics_tab(oof, subgroup, sensitivity, importance)
    with tabs[3]:
        what_if_tab(comparison, predicted_bands)
    with tabs[4]:
        methods_tab()


if __name__ == "__main__":
    main()
