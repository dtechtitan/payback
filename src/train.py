"""Train, evaluate, and export the Payback readiness model."""

import json
import warnings

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, RocCurveDisplay
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.preprocessing import FunctionTransformer
from sklearn.compose import ColumnTransformer

from src.clean import (
    FEATURES, GROUP_FEATURES, load_survey, make_model_data, make_scoring_data,
    normalize_feature_inputs, write_eda,
)
from src.config import DATA_CLEAN, FIGURES, MODELS, RANDOM_STATE
from src.model import SigmoidCalibratedModel


def build_pipeline(estimator) -> Pipeline:
    """Build a categorical preprocessing and classification pipeline."""
    preprocess = ColumnTransformer(
        [("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]), FEATURES)],
        remainder="drop",
    )
    return Pipeline([
        ("normalize", FunctionTransformer(normalize_feature_inputs, validate=False)),
        ("preprocess", preprocess),
        ("model", estimator),
    ])


def _country_split(meta: pd.DataFrame, test_size: float):
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=RANDOM_STATE)
    return next(splitter.split(meta, groups=meta["economycode"]))


def _metrics(model, x, y, weights) -> dict:
    probability = model.predict_proba(x)[:, 1]
    return {
        "roc_auc": float(roc_auc_score(y, probability, sample_weight=weights)),
        "pr_auc": float(average_precision_score(y, probability, sample_weight=weights)),
    }


def _fairness(model, x, y, meta) -> pd.DataFrame:
    scored = meta.copy()
    scored["actual"] = np.asarray(y)
    scored["score"] = model.predict_proba(x)[:, 1]
    scored["weight"] = pd.to_numeric(scored["wgt"], errors="coerce")
    rows = []
    group_labels = {
        "female": {1: "Female", 2: "Male"},
        "urbanicity": {1: "Rural", 2: "Urban"},
    }
    for feature in ["female", "urbanicity"]:
        for group, part in scored.groupby(feature, dropna=False):
            if len(part) == 0 or part["actual"].nunique() < 2:
                auc = np.nan
            else:
                auc = roc_auc_score(part["actual"], part["score"], sample_weight=part["weight"])
            rows.append({
                "dimension": feature,
                "group": group_labels[feature].get(group, "Missing"),
                "n_respondents": len(part),
                "weighted_readiness": np.average(part["score"], weights=part["weight"]),
                "weighted_actual_yes_pct": np.average(part["actual"], weights=part["weight"]) * 100,
                "weighted_roc_auc": auc,
            })
    result = pd.DataFrame(rows)
    result.to_csv(DATA_CLEAN / "fairness.csv", index=False)
    return result


def _export_feature_list(x: pd.DataFrame) -> None:
    values = {name: sorted(x[name].dropna().unique().tolist()) for name in FEATURES}
    payload = [{"name": name, "allowed_values": values[name]} for name in FEATURES]
    (MODELS / "feature_list.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _export_group_scores(model, x: pd.DataFrame, meta: pd.DataFrame) -> None:
    scored = meta.copy()
    scored["readiness"] = model.predict_proba(x)[:, 1]
    scored["wgt"] = pd.to_numeric(scored["wgt"], errors="coerce")
    keys = ["economy", "economycode", *GROUP_FEATURES]
    grouped = scored.groupby(keys, dropna=False, observed=True).apply(
        lambda group: pd.Series({
            "readiness": np.average(group["readiness"], weights=group["wgt"]),
            "people_weighted": group["wgt"].sum(),
            "n_respondents": len(group),
        }), include_groups=False,
    ).reset_index()
    grouped = grouped.loc[grouped["n_respondents"] >= 30]
    grouped.to_csv(DATA_CLEAN / "group_scores.csv", index=False)
    country = scored.groupby(["economy", "economycode"], dropna=False).apply(
        lambda group: pd.Series({"readiness": np.average(group["readiness"], weights=group["wgt"])}),
        include_groups=False,
    ).reset_index()
    country.to_csv(DATA_CLEAN / "country_readiness.csv", index=False)


def run_training() -> dict:
    """Train models and write application, evaluation, and chart outputs."""
    for folder in [DATA_CLEAN, MODELS, FIGURES]:
        folder.mkdir(parents=True, exist_ok=True)
    data = load_survey()
    summary = write_eda(data)
    x, y, meta = make_model_data(data)
    score_x, score_meta = make_scoring_data(data)
    train_val, heldout = _country_split(meta, 0.2)
    train_ix, calibration_ix = _country_split(meta.iloc[train_val].reset_index(drop=True), 0.2)
    train = train_val[train_ix]
    calibration = train_val[calibration_ix]
    if y.iloc[train].nunique() < 2 or y.iloc[heldout].nunique() < 2:
        raise ValueError("Country split produced a single target class; adjust split seed or test share.")

    weights = pd.to_numeric(meta["wgt"], errors="coerce").to_numpy()
    baseline = build_pipeline(LogisticRegression(max_iter=1000, class_weight="balanced"))
    baseline.fit(x.iloc[train], y.iloc[train], model__sample_weight=weights[train])
    main = build_pipeline(LGBMClassifier(
        n_estimators=350, learning_rate=0.04, num_leaves=20, max_depth=-1,
        class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1, verbosity=-1,
    ))
    main.fit(x.iloc[train], y.iloc[train], model__sample_weight=weights[train])
    calibration_probability = np.clip(main.predict_proba(x.iloc[calibration])[:, 1], 1e-6, 1 - 1e-6)
    calibration_logit = np.log(calibration_probability / (1 - calibration_probability)).reshape(-1, 1)
    calibrator = LogisticRegression(max_iter=1000)
    calibrator.fit(calibration_logit, y.iloc[calibration], sample_weight=weights[calibration])
    calibrated = SigmoidCalibratedModel(main, calibrator)

    metrics = {
        "target": "fin22a = 1 (formal borrowing in past 12 months)",
        "weighted_target_eda": {key: value for key, value in summary.items() if key != "missing_by_column_pct"},
        "held_out_economies": sorted(meta.iloc[heldout]["economy"].unique().tolist()),
        "baseline_logistic": _metrics(baseline, x.iloc[heldout], y.iloc[heldout], weights[heldout]),
        "lightgbm_calibrated": _metrics(calibrated, x.iloc[heldout], y.iloc[heldout], weights[heldout]),
    }
    (DATA_CLEAN / "model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    _fairness(calibrated, x.iloc[heldout], y.iloc[heldout], meta.iloc[heldout])
    _export_group_scores(calibrated, score_x, score_meta)
    _export_feature_list(score_x)
    joblib.dump(calibrated, MODELS / "readiness.joblib", compress=3)
    _plot_roc(baseline, calibrated, x.iloc[heldout], y.iloc[heldout], weights[heldout])
    _plot_shap(main, x.iloc[train], x.iloc[heldout])
    _plot_fairness()
    return metrics


def _plot_roc(baseline, model, x, y, weights):
    fig, ax = plt.subplots(figsize=(6, 5))
    RocCurveDisplay.from_predictions(
        y, baseline.predict_proba(x)[:, 1], sample_weight=weights, ax=ax, name="Logistic baseline"
    )
    RocCurveDisplay.from_predictions(
        y, model.predict_proba(x)[:, 1], sample_weight=weights, ax=ax, name="Calibrated LightGBM"
    )
    fig.tight_layout()
    fig.savefig(FIGURES / "roc_curve.png", dpi=150)
    plt.close(fig)


def _plot_shap(model, background, sample):
    try:
        import shap
        transformed = model.named_steps["preprocess"].transform(sample.iloc[:1000])
        if hasattr(transformed, "toarray"):
            transformed = transformed.toarray()
        names = model.named_steps["preprocess"].get_feature_names_out()
        explainer = shap.TreeExplainer(model.named_steps["model"])
        explanation = explainer(transformed)
        shap.summary_plot(explanation, feature_names=names, show=False, max_display=15)
        plt.tight_layout()
        plt.savefig(FIGURES / "shap_summary.png", dpi=150, bbox_inches="tight")
        plt.close()
    except Exception as error:
        warnings.warn(f"SHAP chart could not be generated: {error}")


def _plot_fairness():
    frame = pd.read_csv(DATA_CLEAN / "fairness.csv")
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))
    for ax, dimension in zip(axes, ["female", "urbanicity"]):
        subset = frame.loc[frame["dimension"] == dimension]
        ax.bar(subset["group"], subset["weighted_readiness"])
        ax.set_title("Gender" if dimension == "female" else "Residence")
        ax.set_xlabel("Group")
        ax.set_ylabel("Weighted mean readiness")
    fig.tight_layout()
    fig.savefig(FIGURES / "fairness.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_training(), indent=2))
