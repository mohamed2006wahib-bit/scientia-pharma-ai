"""Finite-sample split-conformal residual quantile for separately calibrated models."""
import math
import numpy as np


def conformal_half_width(y_calibration, predictions, miscoverage=.1):
    actual = np.asarray(y_calibration, dtype=float)
    predicted = np.asarray(predictions, dtype=float)
    if actual.ndim != 1 or predicted.shape != actual.shape or len(actual) < 2:
        raise ValueError("Calibration outcomes and predictions must be equal one-dimensional arrays of length >= 2")
    if not (0 < miscoverage < 1) or not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError("Invalid calibration values or miscoverage")
    rank = min(len(actual)-1, math.ceil((len(actual)+1)*(1-miscoverage))-1)
    return float(np.sort(np.abs(actual-predicted))[rank])


def interval(prediction, half_width):
    if not np.isfinite(prediction) or not np.isfinite(half_width) or half_width < 0:
        raise ValueError("Prediction and half width must be finite; width must be nonnegative")
    return {"lower_pic50": float(prediction-half_width), "upper_pic50": float(prediction+half_width),
            "half_width_pic50": float(half_width), "calibrated_probability": None}
