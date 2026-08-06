"""Repeat-purchase propensity model: feature engineering, training, evaluation, sizing."""

import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    roc_auc_score,
    precision_recall_curve,
    f1_score,
    classification_report,
    roc_curve,
)


def engineer_features(users: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """Build the propensity model feature set from user and order history.

    Target is 'repeat_purchaser' (1 if the user made 2+ orders). Only users
    with at least one purchase are included -- non-purchasers are out of scope
    for a repeat-purchase model.

    Parameters
    ----------
    users : pd.DataFrame
        dim_users data.
    orders : pd.DataFrame
        fct_orders data.
    """
    purchasers = users[users["total_orders"] >= 1].copy()
    purchasers["repeat_purchaser"] = (purchasers["total_orders"] >= 2).astype(int)

    if "item_category" in orders.columns:
        cat_breadth = (
            orders.groupby("user_pseudo_id")["item_category"]
            .nunique()
            .reset_index()
            .rename(columns={"item_category": "unique_categories"})
        )
        purchasers = purchasers.merge(cat_breadth, on="user_pseudo_id", how="left")
    else:
        purchasers["unique_categories"] = 1

    purchasers["is_email_source"] = (purchasers["acquisition_medium"] == "email").astype(int)
    purchasers["is_organic"] = (purchasers["acquisition_medium"] == "organic").astype(int)
    purchasers["is_mobile"] = (purchasers["primary_device"] == "mobile").astype(int)

    # Large recency values for users with no prior order; fill rather than drop
    purchasers["recency_days"] = purchasers["recency_days"].fillna(999)

    feature_cols = [
        "total_sessions",
        "avg_page_views",
        "avg_session_duration_s",
        "recency_days",
        "total_revenue",
        "avg_order_value",
        "unique_categories",
        "is_email_source",
        "is_organic",
        "is_mobile",
    ]
    return purchasers[["user_pseudo_id", "repeat_purchaser", "first_purchase_cohort"] + feature_cols]


def cohort_train_test_split(
    df: pd.DataFrame,
    cohort_col: str = "first_purchase_cohort",
    split_date: str = "2021-09-01",
):
    """Split by cohort date to prevent data leakage.

    Random splitting is wrong here: a user whose first purchase was in October
    could appear in the training set with features that include purchase history
    from November, which leaks future information.
    """
    split = pd.Timestamp(split_date)
    df = df.copy()
    df[cohort_col] = pd.to_datetime(df[cohort_col].astype(str))
    train = df[df[cohort_col] < split]
    test = df[df[cohort_col] >= split]
    return train, test


def build_logistic_model(X_train, y_train):
    """Logistic regression with standard scaling. Used as a linear baseline."""
    pipe = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")),
    ])
    pipe.fit(X_train, y_train)
    return pipe


def build_gbm_model(X_train, y_train):
    """Gradient boosting classifier with conservative hyperparameters.

    Learning rate and subsample are intentionally conservative to avoid
    overfitting on a 12-month training window with limited repeat purchasers.
    """
    gbm = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        random_state=42,
    )
    gbm.fit(X_train, y_train)
    return gbm


def evaluate_model(model, X_test, y_test, threshold: float = 0.35) -> dict:
    """Evaluate a fitted classifier.

    Threshold is 0.35 rather than 0.5 because the positive class (repeat
    purchasers) is underrepresented. Lowering the threshold trades precision
    for recall, which matters more for a retention campaign use case.

    Parameters
    ----------
    model
        Fitted sklearn model with predict_proba support.
    X_test, y_test
    threshold : float
        Classification probability cutoff.
    """
    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= threshold).astype(int)

    precision, recall, pr_thresholds = precision_recall_curve(y_test, y_prob)
    pr_auc = np.trapz(recall[::-1], precision[::-1])
    fpr, tpr, _ = roc_curve(y_test, y_prob)

    thresh_idx = np.searchsorted(pr_thresholds, threshold)
    return {
        "roc_auc": round(roc_auc_score(y_test, y_prob), 4),
        "pr_auc": round(pr_auc, 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "precision": round(float(precision[thresh_idx]), 4),
        "recall": round(float(recall[thresh_idx]), 4),
        "threshold": threshold,
        "roc_curve": {"fpr": fpr, "tpr": tpr},
        "pr_curve": {"precision": precision, "recall": recall},
        "classification_report": classification_report(y_test, y_pred),
    }


def feature_importance_df(model, feature_names: list) -> pd.DataFrame:
    """Extract feature importances as a sorted DataFrame.

    Handles both GBM (feature_importances_) and logistic regression
    (abs coefficient magnitude via a Pipeline wrapper).
    """
    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_
    elif hasattr(model, "named_steps"):
        clf = model.named_steps.get("clf")
        importances = (
            np.abs(clf.coef_[0]) if hasattr(clf, "coef_") else clf.feature_importances_
        )
    else:
        raise ValueError(f"Cannot extract importances from {type(model)}")

    return (
        pd.DataFrame({"feature": feature_names, "importance": importances})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def intervention_sizing(
    rfm_df: pd.DataFrame,
    model,
    X_at_risk: pd.DataFrame,
    threshold: float = 0.35,
    campaign_conversion_rate: float = 0.25,
    avg_order_value: float = 58.0,
) -> dict:
    """Estimate revenue from a targeted retention campaign on the At-Risk segment.

    Parameters
    ----------
    rfm_df : pd.DataFrame
        RFM output with a 'segment' column.
    model
        Fitted propensity model.
    X_at_risk : pd.DataFrame
        Feature matrix for at-risk users only.
    threshold : float
        Score cutoff for "likely to respond."
    campaign_conversion_rate : float
        Expected email campaign conversion rate.
    avg_order_value : float
        Average order value in USD.
    """
    probs = model.predict_proba(X_at_risk)[:, 1]
    n_scoreable = len(probs)
    n_above_threshold = int((probs >= threshold).sum())
    n_expected_converts = int(n_above_threshold * campaign_conversion_rate)
    expected_revenue = n_expected_converts * avg_order_value

    # $0.40 CPM is a conservative email delivery cost estimate
    email_cost = n_above_threshold * 0.40 / 1000
    roi = expected_revenue / email_cost if email_cost > 0 else float("inf")

    return {
        "at_risk_users_scored": n_scoreable,
        "above_threshold": n_above_threshold,
        "pct_above_threshold": round(n_above_threshold / n_scoreable * 100, 1),
        "expected_conversions": n_expected_converts,
        "expected_revenue": round(expected_revenue, 2),
        "email_cost_usd": round(email_cost, 2),
        "roi": round(roi, 1),
        "avg_order_value_used": avg_order_value,
        "campaign_conversion_rate": campaign_conversion_rate,
    }
