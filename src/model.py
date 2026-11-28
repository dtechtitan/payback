"""Model wrappers used by the Payback application."""

import numpy as np


class SigmoidCalibratedModel:
    """Wrap a fitted classifier with a sigmoid probability adjustment."""

    def __init__(self, estimator, calibrator):
        self.estimator = estimator
        self.calibrator = calibrator

    def predict_proba(self, features):
        """Return calibrated probabilities for one or more applicants."""
        raw = np.clip(self.estimator.predict_proba(features)[:, 1], 1e-6, 1 - 1e-6)
        logit = np.log(raw / (1 - raw)).reshape(-1, 1)
        positive = self.calibrator.predict_proba(logit)[:, 1]
        return np.column_stack([1 - positive, positive])

    def predict(self, features):
        """Return the most likely class for each applicant."""
        return (self.predict_proba(features)[:, 1] >= 0.5).astype(int)
