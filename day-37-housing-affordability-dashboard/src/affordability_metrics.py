"""Day 37 — Housing Affordability Dashboard: shared metric definitions.

One implementation of every ratio/index used by the pipeline, charts,
dashboard, SQL parity twins and tests (plan §3, §5). All ratios are
screening ratios, not mortgage affordability: no interest rate, down
payment, taxes, insurance, HOA/PMI or credit terms are modelled.

Definitions (fixed by plan §3):
- price-to-income = annual-mean ZHVI / ACS median household income
  ("years of median household income"; ZHVI is a typical home value,
  not a median sale price).
- rent-to-income = 12 * ACS median gross rent / ACS median household
  income. The denominator is ALL households, not renter households, so
  this median-rent-to-median-income ratio is a burden proxy below true
  renter burden; the 30% cost-burden threshold does not apply to it.
- price-to-rent (state) = annual-mean ZHVI / (12 * ACS gross rent);
  price-to-rent (metro) = ZHVI metro / (12 * ZORI metro). Different
  rent concepts and geographies: never spliced or jointly ranked.
"""

from __future__ import annotations

import pandas as pd

# (abbreviation, state name, state FIPS) for the 50 states + DC.
# Puerto Rico (FIPS 72) is excluded to match ZHVI's 51 states (plan §3).
STATES: tuple[tuple[str, str, str], ...] = (
    ("AL", "Alabama", "01"),
    ("AK", "Alaska", "02"),
    ("AZ", "Arizona", "04"),
    ("AR", "Arkansas", "05"),
    ("CA", "California", "06"),
    ("CO", "Colorado", "08"),
    ("CT", "Connecticut", "09"),
    ("DE", "Delaware", "10"),
    ("DC", "District of Columbia", "11"),
    ("FL", "Florida", "12"),
    ("GA", "Georgia", "13"),
    ("HI", "Hawaii", "15"),
    ("ID", "Idaho", "16"),
    ("IL", "Illinois", "17"),
    ("IN", "Indiana", "18"),
    ("IA", "Iowa", "19"),
    ("KS", "Kansas", "20"),
    ("KY", "Kentucky", "21"),
    ("LA", "Louisiana", "22"),
    ("ME", "Maine", "23"),
    ("MD", "Maryland", "24"),
    ("MA", "Massachusetts", "25"),
    ("MI", "Michigan", "26"),
    ("MN", "Minnesota", "27"),
    ("MS", "Mississippi", "28"),
    ("MO", "Missouri", "29"),
    ("MT", "Montana", "30"),
    ("NE", "Nebraska", "31"),
    ("NV", "Nevada", "32"),
    ("NH", "New Hampshire", "33"),
    ("NJ", "New Jersey", "34"),
    ("NM", "New Mexico", "35"),
    ("NY", "New York", "36"),
    ("NC", "North Carolina", "37"),
    ("ND", "North Dakota", "38"),
    ("OH", "Ohio", "39"),
    ("OK", "Oklahoma", "40"),
    ("OR", "Oregon", "41"),
    ("PA", "Pennsylvania", "42"),
    ("RI", "Rhode Island", "44"),
    ("SC", "South Carolina", "45"),
    ("SD", "South Dakota", "46"),
    ("TN", "Tennessee", "47"),
    ("TX", "Texas", "48"),
    ("UT", "Utah", "49"),
    ("VT", "Vermont", "50"),
    ("VA", "Virginia", "51"),
    ("WA", "Washington", "53"),
    ("WV", "West Virginia", "54"),
    ("WI", "Wisconsin", "55"),
    ("WY", "Wyoming", "56"),
)
ABBR_BY_NAME: dict[str, str] = {name: abbr for abbr, name, _ in STATES}
NAME_BY_ABBR: dict[str, str] = {abbr: name for abbr, name, _ in STATES}
ABBR_BY_FIPS: dict[str, str] = {fips: abbr for abbr, _, fips in STATES}
PANEL_YEARS: tuple[int, ...] = (2021, 2022, 2023, 2024, 2025)


def price_to_income(zhvi_usd: float, median_hh_income_usd: float) -> float:
    """Years of median household income for a typical home value."""
    return zhvi_usd / median_hh_income_usd


def rent_to_income_pct(gross_rent_usd: float, median_hh_income_usd: float) -> float:
    """Median-rent-to-median-income ratio in percent (x12 identity).

    All-household denominator: a burden proxy, not renter burden, and
    the 30% cost-burden threshold must not be applied to it.
    """
    return 100.0 * 12.0 * gross_rent_usd / median_hh_income_usd


def price_to_rent(zhvi_usd: float, monthly_rent_usd: float) -> float:
    """Typical home value over one year of rent (x12 identity)."""
    return zhvi_usd / (12.0 * monthly_rent_usd)


def growth_pct(start: float, end: float) -> float:
    """Percent change from ``start`` to ``end`` (nominal)."""
    return 100.0 * (end / start - 1.0)


def index_to_base(value: float, base_value: float) -> float:
    """Rebase ``value`` so the base period equals 100."""
    return 100.0 * value / base_value


def median_of_states(values: pd.Series) -> float:
    """Median across the 51 states (not population-weighted, not a U.S.
    estimate — plan §3.7 labelling applies wherever this is published).
    """
    return float(values.median())


def annual_means_from_wide(wide: pd.DataFrame) -> pd.DataFrame:
    """Annual-mean ZHVI per state from the wide ZHVI state file.

    ``wide`` has ``RegionName`` plus one column per month
    (``YYYY-MM-DD``). Returns one row per state-year with the mean of
    the monthly values present, the month count, a partial-year flag
    (fewer than 12 months), the December value where present, and
    indexes on annual means (2000 = 100, 2015 = 100). Sorted by
    state abbreviation then year, deterministically.
    """
    month_cols = [c for c in wide.columns if len(c) == 10 and c[4] == "-"]
    long = wide.melt(
        id_vars=["RegionName"],
        value_vars=month_cols,
        var_name="month",
        value_name="zhvi_usd",
    )
    long["year"] = long["month"].str.slice(0, 4).astype(int)
    long["month_num"] = long["month"].str.slice(5, 7).astype(int)
    grouped = (
        long.groupby(["RegionName", "year"], as_index=False)
        .agg(
            zhvi_annual_mean_usd=("zhvi_usd", "mean"),
            months_in_year=("zhvi_usd", "count"),
        )
        .rename(columns={"RegionName": "state"})
    )
    december = (
        long[long["month_num"] == 12][["RegionName", "year", "zhvi_usd"]]
        .rename(columns={"RegionName": "state", "zhvi_usd": "zhvi_dec_usd"})
        .drop_duplicates(subset=["state", "year"])
    )
    out = grouped.merge(december, on=["state", "year"], how="left")
    out["state_abbr"] = out["state"].map(ABBR_BY_NAME)
    out["is_partial_year"] = out["months_in_year"] < 12
    for base_year in (2000, 2015):
        base = out[out["year"] == base_year].set_index("state_abbr")[
            "zhvi_annual_mean_usd"
        ]
        out[f"zhvi_index_{base_year}"] = [
            index_to_base(value, float(base[abbr]))
            for value, abbr in zip(
                out["zhvi_annual_mean_usd"], out["state_abbr"], strict=True
            )
        ]
    out = out.sort_values(["state_abbr", "year"], kind="mergesort").reset_index(
        drop=True
    )
    return out[
        [
            "state",
            "state_abbr",
            "year",
            "zhvi_annual_mean_usd",
            "zhvi_dec_usd",
            "months_in_year",
            "is_partial_year",
            "zhvi_index_2000",
            "zhvi_index_2015",
        ]
    ]


def add_state_ratios(panel: pd.DataFrame) -> pd.DataFrame:
    """Add the three state ratios (plan §3) to a joined annual panel."""
    out = panel.copy()
    out["price_to_income"] = [
        price_to_income(z, i)
        for z, i in zip(
            out["zhvi_annual_mean_usd"],
            out["acs_median_hh_income_usd"],
            strict=True,
        )
    ]
    out["rent_to_income_pct"] = [
        rent_to_income_pct(r, i)
        for r, i in zip(
            out["acs_median_gross_rent_usd"],
            out["acs_median_hh_income_usd"],
            strict=True,
        )
    ]
    out["price_to_rent_state"] = [
        price_to_rent(z, r)
        for z, r in zip(
            out["zhvi_annual_mean_usd"],
            out["acs_median_gross_rent_usd"],
            strict=True,
        )
    ]
    return out


def ranked_latest_year(panel: pd.DataFrame, year: int) -> pd.DataFrame:
    """States ranked by price-to-income in ``year`` (descending).

    Deterministic tie-break: state abbreviation ascending.
    """
    sub = panel[panel["year"] == year].copy()
    sub = sub.sort_values(
        ["price_to_income", "state_abbr"],
        ascending=[False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    sub["rank"] = range(1, len(sub) + 1)
    return sub
