"""SHAP explanations using XGBoost's native TreeSHAP implementation.

Uses the real, loaded XGBoost model to calculate feature contributions.
Does not depend on the external Python shap package.
"""

import logging
from typing import Any

import numpy as np
import xgboost as xgb

logger = logging.getLogger(__name__)


def compute_shap_values(
    model: Any,
    features: np.ndarray,
    feature_names: list[str],
    max_features: int = 12,
) -> dict[str, float] | None:
    try:
        if not feature_names:
            return None

        matrix = np.asarray(features, dtype=float)

        if matrix.ndim == 1:
            matrix = matrix.reshape(1, -1)

        if matrix.ndim != 2 or matrix.shape[1] != len(feature_names):
            logger.warning("Feature matrix does not match feature names")
            return None

        dmatrix = xgb.DMatrix(
            matrix,
            feature_names=feature_names,
        )

        contributions = np.asarray(
            model.predict(dmatrix, pred_contribs=True)
        )

        if contributions.size == 0:
            return None

        # Binary classification: features + one bias/base-value column.
        if contributions.ndim == 2:
            values = contributions[0, :-1]

        elif contributions.ndim == 3:
            # Select the positive class for binary classification.
            class_index = 1 if contributions.shape[2] == 2 else 0
            values = contributions[0, :, class_index]

        else:
            logger.warning("Unexpected TreeSHAP output shape: %s", contributions.shape)
            return None

        if len(values) != len(feature_names):
            logger.warning("TreeSHAP contribution count does not match feature count")
            return None

        if not np.all(np.isfinite(values)):
            logger.warning("TreeSHAP returned non-finite contributions")
            return None

        ordered = sorted(
            zip(feature_names, values),
            key=lambda item: abs(float(item[1])),
            reverse=True,
        )

        return {
            name: round(float(value), 6)
            for name, value in ordered[:max_features]
        }

    except Exception as exc:
        logger.warning("Native TreeSHAP computation failed: %s", exc)
        return None
