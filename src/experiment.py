"""Experiment utilities: power analysis, synthetic data generation, peeking simulation, DiD."""

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.proportion import proportion_effectsize
from statsmodels.stats.power import NormalIndPower
from typing import Optional


def power_analysis(
    baseline_rate: float,
    mde: float,
    alpha: float = 0.05,
    power: float = 0.80,
    daily_traffic: Optional[int] = None,
) -> dict:
    """Compute required sample size per arm for a two-proportion z-test.

    Parameters
    ----------
    baseline_rate : float
        Control group conversion rate.
    mde : float
        Minimum detectable effect, absolute (e.g. 0.03 for 3pp).
    alpha : float
        Significance level (Type I error rate).
    power : float
        1 - Type II error rate.
    daily_traffic : int, optional
        If provided, also returns estimated runtime in days.
    """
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
    return result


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
    rows = [power_analysis(baseline_rate, mde, alpha, power, daily_traffic) for mde in mde_range]
    return pd.DataFrame(rows)


def generate_experiment_data(
    n_per_arm: int,
    baseline_rate: float,
    true_lift: float,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate synthetic two-arm experiment data with known ground truth.

    Parameters
    ----------
    n_per_arm : int
        Users per arm.
    baseline_rate : float
        Control group conversion rate.
    true_lift : float
        Absolute lift applied to treatment (e.g. 0.03). Set to 0.0 for null.
    seed : int
    """
    rng = np.random.default_rng(seed)
    control = pd.DataFrame({
        "user_id": range(n_per_arm),
        "arm": "control",
        "converted": rng.binomial(1, baseline_rate, n_per_arm),
    })
    treatment = pd.DataFrame({
        "user_id": range(n_per_arm, 2 * n_per_arm),
        "arm": "treatment",
        "converted": rng.binomial(1, baseline_rate + true_lift, n_per_arm),
    })
    return pd.concat([control, treatment], ignore_index=True)


def analyze_experiment(exp_data: pd.DataFrame, alpha: float = 0.05) -> dict:
    """Run a pooled-proportion z-test on two-arm experiment data.

    Parameters
    ----------
    exp_data : pd.DataFrame
        Output of generate_experiment_data() or similarly structured data.
        Must have columns: arm ('control'/'treatment'), converted (0/1).
    alpha : float
    """
    control = exp_data[exp_data["arm"] == "control"]["converted"]
    treatment = exp_data[exp_data["arm"] == "treatment"]["converted"]

    p_c, p_t = control.mean(), treatment.mean()
    n_c, n_t = len(control), len(treatment)

    p_pool = (control.sum() + treatment.sum()) / (n_c + n_t)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = (p_t - p_c) / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    return {
        "control_rate": round(p_c, 4),
        "treatment_rate": round(p_t, 4),
        "estimated_lift": round(p_t - p_c, 4),
        "z_statistic": round(z, 4),
        "p_value": round(p_value, 4),
        "significant": p_value < alpha,
        "alpha": alpha,
    }


def simulate_peeking_bias(
    n_per_arm: int,
    baseline_rate: float,
    true_lift: float,
    n_simulations: int = 1000,
    peek_days: list = None,
    alpha: float = 0.05,
    seed: int = 0,
) -> pd.DataFrame:
    """Simulate how peeking inflates false positive rate vs. a fixed-horizon test.

    Runs n_simulations experiments under two stopping rules:
    - fixed_horizon: test once at the end.
    - peek_any: stop and declare significance at the first significant interim look.

    Parameters
    ----------
    true_lift : float
        Set to 0.0 to measure false positive rate. Set > 0 to measure power.
    peek_days : list
        Fractions of n_per_arm at which to look (e.g. [0.25, 0.5, 0.75, 1.0]).
    """
    if peek_days is None:
        peek_days = [0.25, 0.5, 0.75, 1.0]

    rng = np.random.default_rng(seed)
    results = []

    for _ in range(n_simulations):
        c_all = rng.binomial(1, baseline_rate, n_per_arm)
        t_all = rng.binomial(1, baseline_rate + true_lift, n_per_arm)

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
    return df.groupby("strategy")["significant"].mean().rename(label).reset_index()


def diff_in_diff(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    post_col: str,
) -> dict:
    """Estimate a difference-in-differences treatment effect.

    DiD = (post_treat - pre_treat) - (post_control - pre_control)

    Fits OLS with HC3 robust standard errors for the confidence interval.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain outcome_col (float), treatment_col (0/1), post_col (0/1).
    outcome_col : str
    treatment_col : str
        1 = treatment group, 0 = control.
    post_col : str
        1 = post-period, 0 = pre-period.
    """
    import statsmodels.formula.api as smf

    df2 = df[[outcome_col, treatment_col, post_col]].dropna().copy()
    df2["interaction"] = df2[treatment_col] * df2[post_col]

    means = df2.groupby([treatment_col, post_col])[outcome_col].mean().unstack()
    means.index = ["Control", "Treatment"]
    means.columns = ["Pre", "Post"]
    means["Difference"] = means["Post"] - means["Pre"]
    did_naive = means.loc["Treatment", "Difference"] - means.loc["Control", "Difference"]

    # OLS gives the same point estimate but adds CI from robust SEs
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
        "significant": model.pvalues["interaction"] < 0.05,
    }
