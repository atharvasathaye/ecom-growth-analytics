"""Statistical tests, regression, and multiple comparison correction."""

import pandas as pd
import numpy as np
from scipy.stats import (
    chi2_contingency,
    mannwhitneyu,
    ttest_ind,
    shapiro,
    normaltest,
)
from statsmodels.stats.multitest import multipletests
import statsmodels.api as sm
from typing import Optional


def check_normality(data: np.ndarray, alpha: float = 0.05) -> dict:
    """Choose and run an appropriate normality test."""
    data = np.asarray(data)
    data = data[~np.isnan(data)]
    n = len(data)

    if n < 50:
        stat, p = shapiro(data)
        test_name = "Shapiro-Wilk"
    else:
        stat, p = normaltest(data)
        test_name = "D'Agostino-Pearson"

    return {
        "test": test_name,
        "test_used": test_name,
        "n": n,
        "statistic": round(float(stat), 4),
        "p_value": round(float(p), 4),
        "is_normal": bool(p > alpha),
    }


def proportion_test(
    group1_successes: Optional[int] = None,
    group1_total: Optional[int] = None,
    group2_successes: Optional[int] = None,
    group2_total: Optional[int] = None,
    alpha: float = 0.05,
    control_conversions: Optional[int] = None,
    control_total: Optional[int] = None,
    treatment_conversions: Optional[int] = None,
    treatment_total: Optional[int] = None,
) -> dict:
    """Chi-square test for a difference in proportions between two groups.
    
    Accepts both (group1_successes, group1_total...) and (control_conversions, control_total...).
    """
    if group1_successes is None and control_conversions is not None:
        group1_successes = control_conversions
    if group1_total is None and control_total is not None:
        group1_total = control_total
    if group2_successes is None and treatment_conversions is not None:
        group2_successes = treatment_conversions
    if group2_total is None and treatment_total is not None:
        group2_total = treatment_total

    contingency = np.array([
        [group1_successes, group1_total - group1_successes],
        [group2_successes, group2_total - group2_successes],
    ])
    chi2, p, _, _ = chi2_contingency(contingency)
    n = contingency.sum()
    cramers_v = np.sqrt(chi2 / (n * (min(contingency.shape) - 1)))

    p1 = group1_successes / group1_total
    p2 = group2_successes / group2_total

    return {
        "group1_rate": round(p1, 4),
        "group2_rate": round(p2, 4),
        "absolute_difference": round(p2 - p1, 4),
        "relative_lift": round((p2 - p1) / p1, 4),
        "chi2": round(chi2, 3),
        "p_value": round(p, 4),
        "significant": bool(p < alpha),
        "cramers_v": round(cramers_v, 4),
        "effect_size": "small" if cramers_v < 0.1 else ("medium" if cramers_v < 0.3 else "large"),
        "alpha": alpha,
    }


def continuous_test(
    group1: np.ndarray,
    group2: np.ndarray,
    alpha: float = 0.05,
) -> dict:
    """Compare two continuous groups with the appropriate test."""
    g1 = np.asarray(group1)
    g2 = np.asarray(group2)
    g1 = g1[~np.isnan(g1)]
    g2 = g2[~np.isnan(g2)]

    norm1 = check_normality(g1)
    norm2 = check_normality(g2)
    use_parametric = norm1["is_normal"] and norm2["is_normal"]

    if use_parametric:
        stat, p = ttest_ind(g1, g2)
        test_name = "T-Test (Welch's)"
    else:
        stat, p = mannwhitneyu(g1, g2, alternative="two-sided")
        test_name = "Mann-Whitney U"

    return {
        "test": test_name,
        "test_used": test_name,
        "g1_mean": round(float(g1.mean()), 4),
        "g2_mean": round(float(g2.mean()), 4),
        "g1_median": round(float(np.median(g1)), 4),
        "g2_median": round(float(np.median(g2)), 4),
        "g1_n": len(g1),
        "g2_n": len(g2),
        "absolute_difference": round(float(g2.mean() - g1.mean()), 4),
        "statistic": round(float(stat), 4),
        "p_value": round(float(p), 4),
        "significant": bool(p < alpha),
        "normality_g1": norm1["is_normal"],
        "normality_g2": norm2["is_normal"],
    }


def ols_regression(
    df: pd.DataFrame,
    target: str,
    features: list,
    categorical_cols: list = None,
) -> dict:
    """Fit OLS regression and return coefficients with confidence intervals."""
    df_model = df[[target] + features].dropna().copy()

    if categorical_cols:
        df_model = pd.get_dummies(df_model, columns=categorical_cols, drop_first=True)
        feature_cols = [c for c in df_model.columns if c != target]
    else:
        feature_cols = features

    X = sm.add_constant(df_model[feature_cols])
    y = df_model[target]
    model = sm.OLS(y, X).fit()

    coef_df = pd.DataFrame({
        "feature": model.params.index,
        "coefficient": model.params.values,
        "std_error": model.bse.values,
        "ci_lower": model.conf_int()[0].values,
        "ci_upper": model.conf_int()[1].values,
        "p_value": model.pvalues.values,
        "significant": model.pvalues.values < 0.05,
    })

    return {
        "coefficients": coef_df,
        "params": model.params.to_dict(),
        "p_values": model.pvalues.to_dict(),
        "r_squared": round(float(model.rsquared), 4),
        "adj_r_squared": round(float(model.rsquared_adj), 4),
        "n_obs": int(model.nobs),
        "f_statistic": round(float(model.fvalue), 3),
        "f_pvalue": round(float(model.f_pvalue), 4),
        "model": model,
    }


def correct_multiple_comparisons(
    p_values: list,
    method: str = "fdr_bh",
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Apply multiple comparison correction to a list of p-values."""
    reject, p_corrected, _, _ = multipletests(p_values, alpha=alpha, method=method)
    return pd.DataFrame({
        "p_value_raw": p_values,
        "original_p": p_values,
        "p_value_adjusted": p_corrected,
        "corrected_p": p_corrected,
        "reject_h0": reject,
        "reject_null": reject,
        "method": method,
    })
