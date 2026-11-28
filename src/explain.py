"""Create short SHAP explanations for individual Payback scores."""

import pandas as pd
import shap
from src.clean import FEATURES


def explain_applicant(model, features: pd.DataFrame, top_n: int = 3) -> list[dict]:
    """Return the strongest feature reasons behind one applicant's score."""
    pipeline = model.estimator
    normalized = pipeline.named_steps["normalize"].transform(features)
    preprocessor = pipeline.named_steps["preprocess"]
    transformed = preprocessor.transform(normalized)
    if hasattr(transformed, "toarray"):
        transformed = transformed.toarray()
    names = preprocessor.get_feature_names_out()
    explainer = shap.TreeExplainer(pipeline.named_steps["model"])
    values = explainer.shap_values(transformed)
    if isinstance(values, list):
        values = values[1]
    elif getattr(values, "ndim", 0) == 3:
        values = values[:, :, 1]
    contributions = values[0]
    grouped = {}
    for name, contribution in zip(names, contributions):
        encoded_name = str(name).split("__", 1)[-1]
        feature = next(
            (candidate for candidate in sorted(FEATURES, key=len, reverse=True)
             if encoded_name == candidate or encoded_name.startswith(candidate + "_")),
            encoded_name,
        )
        grouped[feature] = grouped.get(feature, 0.0) + float(contribution)
    ranked = sorted(grouped.items(), key=lambda item: abs(item[1]), reverse=True)[:top_n]
    return [
        {
            "feature": name,
            "contribution": value,
            "direction": "increases" if value > 0 else "decreases",
        }
        for name, value in ranked
    ]
