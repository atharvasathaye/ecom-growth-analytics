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


def check_normality(data: np.ndarray, alpha: float = 0.05) -> dict:
    """Choose and run an appropriate normality test.

    Uses Shapiro-Wilk for n < 50 (more powerful on small samples) and
    D'Agostino-Pearson for n >= 50 (robust on larger samples where Shapiro
    loses sensitivity).
    """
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
        "n": n,
        "statistic": round(float(stat), 4),
        "p_value": round(float(p), 4),
        "is_normal": p > alpha,
    }


def proportion_test(
    group1_successes: int,
    group1_total: int,
    group2_successes: int,
    group2_total: int,
    alpha: float = 0.05,
) -> dict:
    """Chi-square test for a difference in proportions between two groups."""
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
        "significant": p < alpha,
        "cramers_v": round(cramers_v, 4),
        "effect_size": "small" if cramers_v < 0.1 else ("medium" if cramers_v < 0.3 else "large"),
        "alpha": alpha,
    }


def continuous_test(
    group1: np.ndarray,
    group2: np.ndarray,
    alpha: float = 0.05,
) -> dict:
    """Compare two continuous groups with the appropriate test.

    Checks normality for both groups first. Uses Welch's t-test when both
    groups are normal; Mann-Whitney U otherwise.
    """
    g1 = group1[~np.isnan(group1)]
    g2 = group2[~np.isnan(group2)]

    norm1 = check_normality(g1)
    norm2 = check_normality(g2)
    use_parametric = norm1["is_normal"] and norm2["is_normal"]

    if use_parametric:
        stat, p = ttest_ind(g1, g2)
        test_name = "Welch's t-test"
    else:
        stat, p = mannwhitneyu(g1, g2, alternative="two-sided")
        test_name = "Mann-Whitney U"

    return {
        "test": test_name,
        "g1_mean": round(float(g1.mean()), 4),
        "g2_mean": round(float(g2.mean()), 4),
        "g1_median": round(float(np.median(g1)), 4),
        "g2_median": round(float(np.median(g2)), 4),
        "g1_n": len(g1),
        "g2_n": len(g2),
        "statistic": round(float(stat), 4),
        "p_value": round(float(p), 4),
        "significant": p < alpha,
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
        "r_squared": round(model.rsquared, 4),
        "adj_r_squared": round(model.rsquared_adj, 4),
        "n_obs": int(model.nobs),
        "f_statistic": round(model.fvalue, 3),
        "f_pvalue": round(model.f_pvalue, 4),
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
        "p_value_adjusted": p_corrected,
        "reject_h0": reject,
        "method": method,
    })
