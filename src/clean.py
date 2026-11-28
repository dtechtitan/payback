"""Prepare Global Findex responses for the Payback readiness model."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_CLEAN, DATA_RAW

TARGET = "fin22a"
FEATURES = [
    "age", "educ", "inc_q", "emp_in", "account_fin", "account_mob",
    "saved", "receive_wages",
]
GROUP_FEATURES = ["age_band", "female", "urbanicity", "emp_in"]
SPECIAL_CODES = {3: "Don't know", 4: "Refused"}
FEATURE_MISSING_CODES = {"receive_wages": {5}}


def find_raw_file(pattern: str) -> Path:
    """Find the single raw survey file matching a pattern."""
    matches = list(DATA_RAW.glob(pattern))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected one file matching {pattern!r} in {DATA_RAW}; found {len(matches)}."
        )
    return matches[0]


def load_survey() -> pd.DataFrame:
    """Load the labelled Global Findex respondent file."""
    path = find_raw_file("*labelled*112425*.csv")
    return pd.read_csv(path, low_memory=False)


def validate_columns(data: pd.DataFrame) -> None:
    """Check the survey contains fields needed for cleaning and scoring."""
    required = {TARGET, "economy", "economycode", "wgt", *FEATURES, *GROUP_FEATURES[1:]}
    missing = sorted(required - set(data.columns))
    if missing:
        raise ValueError(f"Required Global Findex columns are missing: {missing}")


def target_eda(data: pd.DataFrame) -> dict:
    """Summarize target response codes, missingness, and weighted prevalence."""
    values = pd.to_numeric(data[TARGET], errors="coerce")
    valid = values.isin([1, 2])
    weights = pd.to_numeric(data["wgt"], errors="coerce")
    yes = values.eq(1)
    valid_weights = weights.where(valid)
    return {
        "target": TARGET,
        "n_rows": int(len(data)),
        "missing_pct": float(values.isna().mean() * 100),
        "codes": values.value_counts(dropna=False).sort_index().to_dict(),
        "unweighted_yes_pct_valid": float(yes[valid].mean() * 100),
        "weighted_yes_pct_valid": float(weights[valid & weights.notna()].where(yes).sum() / valid_weights.sum() * 100),
        "valid_n": int(valid.sum()),
        "special_and_missing_pct": {
            str(code): float(values.eq(code).mean() * 100) for code in [3, 4]
        } | {"system_missing": float(values.isna().mean() * 100)},
        "missing_by_column_pct": data.isna().mean().mul(100).sort_values(ascending=False),
    }


def make_model_data(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Keep valid target rows and application-time features, weights, and groups."""
    validate_columns(data)
    target = pd.to_numeric(data[TARGET], errors="coerce")
    keep = target.isin([1, 2]) & pd.to_numeric(data["wgt"], errors="coerce").gt(0)
    frame = data.loc[keep].copy()
    y = target.loc[keep].eq(1).astype(int)
    x, meta = _features_and_metadata(frame)
    return x, y, meta


def make_scoring_data(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Prepare all respondents for country and group readiness summaries."""
    validate_columns(data)
    return _features_and_metadata(data)


def _features_and_metadata(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Keep these survey codes as categories so their numeric labels are not treated as a scale.
    x = frame[FEATURES].copy()
    for name in FEATURES:
        x[name] = x[name].map(
            lambda value: _clean_value(value, FEATURE_MISSING_CODES.get(name, set()))
        )
    meta = frame[["economy", "economycode", "wgt", *GROUP_FEATURES[1:]]].copy()
    meta["age_band"] = pd.cut(
        pd.to_numeric(frame["age"], errors="coerce"),
        bins=[14, 24, 34, 44, 54, 64, np.inf],
        labels=["15-24", "25-34", "35-44", "45-54", "55-64", "65+"],
        right=True,
    ).astype("string")
    for column in ["female", "urbanicity", "emp_in"]:
        meta[column] = frame[column]
    return x, meta


def _clean_value(value, missing_codes=()):
    if pd.isna(value):
        return np.nan
    if value in missing_codes:
        return np.nan
    # Findex categorical fields use special values 3/4 or 4/5 depending on the item;
    # their labelled CSV normally supplies labels, so preserve only the documented labels.
    label = str(value).strip()
    if label.lower() in {"don't know", "dont know", "refused", "not applicable", "not asked"}:
        return np.nan
    return label


def normalize_feature_inputs(features: pd.DataFrame) -> pd.DataFrame:
    """Convert applicant values to the same categories used during model fitting."""
    frame = features.copy()
    for name in FEATURES:
        frame[name] = frame[name].map(lambda value: np.nan if pd.isna(value) else str(value))
    return frame


def write_eda(data: pd.DataFrame, output_dir: Path = DATA_CLEAN) -> dict:
    """Write compact EDA tables for the notebook and judges."""
    output_dir.mkdir(parents=True, exist_ok=True)
    summary = target_eda(data)
    summary["missing_by_column_pct"].rename("missing_pct").to_csv(output_dir / "missingness.csv")
    codes = pd.to_numeric(data[TARGET], errors="coerce").value_counts(dropna=False).sort_index()
    codes.rename_axis("code").rename("respondents").to_csv(output_dir / "target_codes.csv")
    with (output_dir / "target_summary.json").open("w", encoding="utf-8") as file:
        serializable = {key: value for key, value in summary.items() if key != "missing_by_column_pct"}
        json.dump(serializable, file, indent=2)
    return summary
