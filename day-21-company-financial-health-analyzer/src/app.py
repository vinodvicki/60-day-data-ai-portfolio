"""Day 21 — Streamlit financial ratio dashboard.

Reads the processed CSVs and chart PNGs only; no network, no live fetch.
Run: ``streamlit run src/app.py`` from the day folder.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _money(value: float | None, digits: int = 1) -> str:
    """Format a USD value as billions, e.g. 478.8 (USD billions)."""
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value / 1_000_000_000:.{digits}f}"


def _pct(value: float | None, digits: int = 1) -> str:
    """Format a ratio as a percentage."""
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value * 100:.{digits}f}%"


def _num(value: float | None, digits: int = 2) -> str:
    """Format a ratio as a plain number."""
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.{digits}f}"


def main() -> None:
    """Render the dashboard."""
    root = project_root()
    processed = root / "data" / "processed"
    summary = pd.read_csv(processed / "company_summary.csv")
    ratios = pd.read_csv(processed / "ratios.csv")
    zscore = pd.read_csv(processed / "zscore.csv")
    macro = pd.read_csv(processed / "macro_annual.csv")

    st.set_page_config(page_title="Company Financial Health Analyzer", layout="wide")
    st.title("Company Financial Health Analyzer")
    st.markdown(
        "Revenue, margins, leverage and liquidity for six large US companies, "
        "from their reported 10-K filings (SEC EDGAR), FY2019 to the latest "
        "filed year. This is an educational analytics prototype — **not "
        "investment advice**."
    )

    tickers = sorted(summary["ticker"].tolist())
    names = dict(zip(summary["ticker"], summary["company"]))
    ticker = st.selectbox(
        "Company",
        tickers,
        format_func=lambda t: f"{names[t]} ({t})",
    )
    row = summary[summary["ticker"] == ticker].iloc[0]
    latest_fy = int(row["latest_fy"])

    st.subheader(f"{names[ticker]} — latest filed year FY{latest_fy}")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Revenue (USD billions)", _money(float(row["revenue_latest"])))
    col2.metric("Net margin", _pct(float(row["net_margin_latest"])))
    col3.metric("Current ratio", _num(float(row["current_ratio_latest"])))
    if pd.notna(row["zprime_latest"]):
        z_value = f"{row['band_latest']} ({float(row['zprime_latest']):.2f})"
    else:
        z_value = "not available"
    col4.metric("Altman Z' band", z_value)

    st.subheader("Ratio history")
    company_ratios = ratios[ratios["ticker"] == ticker].sort_values("fiscal_year")

    def _pct_cell(value: float | None) -> str:
        return "n/a" if value is None or pd.isna(value) else f"{value * 100:.1f}%"

    def _num_cell(value: float | None) -> str:
        return "n/a" if value is None or pd.isna(value) else f"{value:.2f}"

    show = pd.DataFrame(
        {
            "FY": company_ratios["fiscal_year"].astype(int),
            "Revenue growth": [_pct_cell(v) for v in company_ratios["revenue_growth"]],
            "Gross margin": [_pct_cell(v) for v in company_ratios["gross_margin"]],
            "Operating margin": [
                _pct_cell(v) for v in company_ratios["operating_margin"]
            ],
            "Net margin": [_pct_cell(v) for v in company_ratios["net_margin"]],
            "ROE": [_pct_cell(v) for v in company_ratios["roe"]],
            "Current ratio": [_num_cell(v) for v in company_ratios["current_ratio"]],
            "Debt / equity": [_num_cell(v) for v in company_ratios["debt_to_equity"]],
            "Interest coverage": [
                _num_cell(v) for v in company_ratios["interest_coverage"]
            ],
            "OCF margin": [_pct_cell(v) for v in company_ratios["ocf_margin"]],
        }
    )
    st.dataframe(show, width="stretch", hide_index=True)

    st.subheader("Altman Z' history (book-equity variant)")
    company_z = zscore[zscore["ticker"] == ticker].sort_values("fiscal_year")
    zshow = pd.DataFrame(
        {
            "FY": company_z["fiscal_year"].astype(int),
            "Z'": [_num_cell(v) for v in company_z["zprime"]],
            "Band": company_z["band"],
            "Health label": company_z["health_label"],
        }
    )
    st.dataframe(zshow, width="stretch", hide_index=True)
    st.markdown(
        "Bands: Z' above 2.90 Safe, 1.23–2.90 Grey zone, below 1.23 Distress "
        "zone. The classification uses reported figures only — it is not a "
        "default prediction."
    )

    st.subheader("Charts")
    for chart in (
        "01_revenue_growth.png",
        "02_margins.png",
        "03_leverage_liquidity.png",
        "04_zscore.png",
    ):
        st.image(str(root / "outputs" / "charts" / chart), width="stretch")

    st.subheader("Macro context (FRED, annual averages)")
    st.dataframe(macro, width="stretch", hide_index=True)
    st.markdown(
        "DGS10 is the 10-year Treasury yield; BAA is Moody's BAA corporate "
        "bond yield. 2026 averages are partial-year (DGS10 to 25 Nov 2026, "
        "BAA to Oct 2026). Context only — no company ratio depends on them."
    )

    st.subheader("Assumptions — read before comparing")
    st.markdown(
        "- Annual figures only, from 10-K filings via SEC EDGAR. Fiscal "
        "years end in different months (Apple September, Microsoft June, "
        "NVIDIA/Walmart January, Amazon/J&J December) — compare FY to FY, "
        "not calendar to calendar.\n"
        "- Ratios use year-end balance-sheet values, not averages.\n"
        "- Long-term debt is the noncurrent portion only. Total "
        "liabilities for Amazon/Walmart are Assets minus Equity "
        "(accounting identity). Amazon/Walmart gross profit is revenue "
        "minus the filer's cost-of-sales tag (derived).\n"
        "- J&J reports no operating-income tag, so its operating margin, "
        "interest coverage and Altman Z' are not available.\n"
        "- Interest coverage is available only to FY2023 (FY2024 for "
        "Microsoft/NVIDIA) — filers stopped tagging interest expense in "
        "later years. NVIDIA's free cash flow starts FY2024 (capex tag).\n"
        "- Altman Z' is the book-equity variant (Altman 1983); it "
        "classifies reported-figure health only.\n"
        "- No forecast is made — this day describes reported history."
    )
    st.markdown(
        "Source: U.S. Securities and Exchange Commission, EDGAR company "
        "facts and submissions APIs (data.sec.gov), accessed 2026-11-28. "
        "Macro series: Federal Reserve Bank of St. Louis (FRED), DGS10 and "
        "BAA."
    )


if __name__ == "__main__":
    main()
