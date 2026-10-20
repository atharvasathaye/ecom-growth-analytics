"""Experiment utilities: power analysis, synthetic data generation, peeking simulation, DiD."""

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_effectsize
from statsmodels.stats.power import NormalIndPower
from typing import Optional, Union


def power_analysis(
    baseline_rate: Optional[float] = None,
    mde: float = 0.02,
    alpha: float = 0.05,
    power: float = 0.80,
    daily_traffic: Optional[int] = None,
    baseline_conversion: Optional[float] = None,
    return_dict: bool = False,
) -> Union[int, dict]:
    """Compute required sample size per arm for a two-proportion z-test.

    If daily_traffic is provided or return_dict is True, returns a dict with details.
    Otherwise returns integer sample size per arm.
    """
    if baseline_rate is None:
        if baseline_conversion is not None:
            baseline_rate = baseline_conversion
        else:
            raise ValueError("baseline_rate or baseline_conversion must be provided")

    treatment_rate = baseline_rate + mde
    effect_size = proportion_effectsize(baseline_rate, treatment_rate)
    n = int(np.ceil(NormalIndPower().solve_power(
        effect_size=effect_size,
        alpha=alpha,
        power=power,
        alternative="two-sided",
    )))

    result = {
        "baseline_rate": baseline_rate,
        "baseline_conversion": baseline_rate,
        "treatment_rate": treatment_rate,
        "mde_absolute": mde,
        "mde_relative": round(mde / baseline_rate, 4),
        "alpha": alpha,
        "power": power,
        "effect_size_cohens_h": round(abs(effect_size), 4),
        "sample_per_arm": n,
        "total_sample": n * 2,
    }
    if daily_traffic:
        result["runtime_days"] = int(np.ceil(n * 2 / daily_traffic))

    if return_dict or daily_traffic is not None:
        return result
    return n


def power_sensitivity_table(
    baseline_rate: float,
    mde_range: list = None,
    alpha: float = 0.05,
    power: float = 0.80,
    daily_traffic: int = None,
) -> pd.DataFrame:
    """Build a sensitivity table of MDE vs. required sample size and runtime."""
    if mde_range is None:
        mde_range = [0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.10]
    rows = [
        power_analysis(
            baseline_rate=baseline_rate,
            mde=mde,
            alpha=alpha,
            power=power,
            daily_traffic=daily_traffic,
            return_dict=True
        )
        for mde in mde_range
    ]
    return pd.DataFrame(rows)


def generate_experiment_data(
    n_per_arm: Optional[int] = None,
    baseline_rate: Optional[float] = None,
    true_lift: float = 0.0,
    seed: int = 42,
    sample_size: Optional[int] = None,
    baseline_conv: Optional[float] = None,
) -> pd.DataFrame:
    """Generate synthetic two-arm experiment data with known ground truth."""
    if n_per_arm is None and sample_size is not None:
        n_per_arm = sample_size
    if baseline_rate is None and baseline_conv is not None:
        baseline_rate = baseline_conv
    if n_per_arm is None or baseline_rate is None:
        raise ValueError("n_per_arm (or sample_size) and baseline_rate (or baseline_conv) required")

    rng = np.random.default_rng(seed)
    control = pd.DataFrame({
        "user_id": range(n_per_arm),
        "arm": "control",
        "group": "control",
        "converted": rng.binomial(1, baseline_rate, n_per_arm),
    })
    treatment = pd.DataFrame({
        "user_id": range(n_per_arm, 2 * n_per_arm),
        "arm": "treatment",
        "group": "treatment",
        "converted": rng.binomial(1, max(0.0, min(1.0, baseline_rate + true_lift)), n_per_arm),
    })
    return pd.concat([control, treatment], ignore_index=True)


def analyze_experiment(exp_data: pd.DataFrame, alpha: float = 0.05) -> dict:
    """Run a pooled-proportion z-test on two-arm experiment data."""
    col = "arm" if "arm" in exp_data.columns else "group"
    control = exp_data[exp_data[col] == "control"]["converted"]
    treatment = exp_data[exp_data[col] == "treatment"]["converted"]

    p_c, p_t = control.mean(), treatment.mean()
    n_c, n_t = len(control), len(treatment)

    p_pool = (control.sum() + treatment.sum()) / (n_c + n_t)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = (p_t - p_c) / se if se > 0 else 0.0
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    return {
        "control_rate": round(p_c, 4),
        "treatment_rate": round(p_t, 4),
        "estimated_lift": round(p_t - p_c, 4),
        "z_statistic": round(z, 4),
        "p_value": round(p_value, 4),
        "significant": bool(p_value < alpha),
        "alpha": alpha,
    }


def simulate_peeking_bias(
    n_per_arm: Optional[int] = None,
    baseline_rate: float = 0.10,
    true_lift: float = 0.0,
    n_simulations: int = 100,
    peek_days: list = None,
    alpha: float = 0.05,
    seed: int = 0,
    max_sample: Optional[int] = None,
    peek_interval: Optional[int] = None,
) -> pd.DataFrame:
    """Simulate how peeking inflates false positive rate vs. a fixed-horizon test."""
    if n_per_arm is None and max_sample is not None:
        n_per_arm = max_sample // 2

    if n_per_arm is None:
        n_per_arm = 500

    if peek_days is None:
        if peek_interval and max_sample:
            peek_days = [i / (n_per_arm) for i in range(peek_interval, n_per_arm + 1, peek_interval)]
        else:
            peek_days = [0.25, 0.5, 0.75, 1.0]

    rng = np.random.default_rng(seed)
    results = []

    for _ in range(n_simulations):
        c_all = rng.binomial(1, baseline_rate, n_per_arm)
        t_all = rng.binomial(1, max(0.0, min(1.0, baseline_rate + true_lift)), n_per_arm)

        full_data = pd.DataFrame({
            "arm": ["control"] * n_per_arm + ["treatment"] * n_per_arm,
            "converted": np.concatenate([c_all, t_all]),
        })
        result = analyze_experiment(full_data, alpha)
        results.append({"strategy": "fixed_horizon", "significant": result["significant"]})

        found_sig = False
        for frac in sorted(peek_days):
            n = max(10, int(n_per_arm * frac))
            sub = pd.DataFrame({
                "arm": ["control"] * n + ["treatment"] * n,
                "converted": np.concatenate([c_all[:n], t_all[:n]]),
            })
            if analyze_experiment(sub, alpha)["significant"]:
                found_sig = True
                break
        results.append({"strategy": "peek_any", "significant": found_sig})

    df = pd.DataFrame(results)
    label = "false_positive_rate" if true_lift == 0 else "detection_rate"
    res_df = df.groupby("strategy")["significant"].mean().rename(label).reset_index()
    if label not in res_df.columns:
        res_df[label] = res_df["significant"]
    if "false_positive_rate" not in res_df.columns:
        res_df["false_positive_rate"] = res_df.iloc[:, 1]
    return res_df


def diff_in_diff(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: Optional[str] = None,
    post_col: Optional[str] = None,
) -> dict:
    """Estimate a difference-in-differences treatment effect."""
    import statsmodels.formula.api as smf

    df2 = df.copy()

    # Auto-resolve treatment_col
    if treatment_col is None:
        if "treatment" in df2.columns:
            treatment_col = "treatment"
        elif "group" in df2.columns:
            treatment_col = "_treat_num"
            df2[treatment_col] = (df2["group"].astype(str).str.lower() == "treatment").astype(int)
        else:
            raise ValueError("treatment_col not found in dataframe")

    # Auto-resolve post_col
    if post_col is None:
        if "post" in df2.columns:
            post_col = "post"
        elif "period" in df2.columns:
            post_col = "_post_num"
            df2[post_col] = (df2["period"].astype(str).str.lower() == "post").astype(int)
        else:
            raise ValueError("post_col not found in dataframe")

    df2 = df2[[outcome_col, treatment_col, post_col]].dropna().copy()
    df2["interaction"] = df2[treatment_col] * df2[post_col]

    means = df2.groupby([treatment_col, post_col])[outcome_col].mean().unstack()
    means.index = ["Control", "Treatment"]
    means.columns = ["Pre", "Post"]
    means["Difference"] = means["Post"] - means["Pre"]
    did_naive = means.loc["Treatment", "Difference"] - means.loc["Control", "Difference"]

    formula = f"{outcome_col} ~ {treatment_col} + {post_col} + interaction"
    model = smf.ols(formula, data=df2).fit(cov_type="HC3")
    ci = model.conf_int().loc["interaction"]

    return {
        "means_table": means,
        "did_estimate": round(did_naive, 4),
        "did_ols": round(model.params["interaction"], 4),
        "ci_lower": round(ci[0], 4),
        "ci_upper": round(ci[1], 4),
        "p_value": round(model.pvalues["interaction"], 4),
        "significant": bool(model.pvalues["interaction"] < 0.05),
    }
