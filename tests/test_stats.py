import sys
import os
import pytest
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.stats import check_normality, proportion_test, continuous_test, ols_regression, correct_multiple_comparisons

def test_check_normality_normal_data_large_sample():
    np.random.seed(42)
    data = np.random.normal(0, 1, 100)
    res = check_normality(data)
    assert 'is_normal' in res
    assert 'p_value' in res
    assert 'test_used' in res
    assert res['is_normal'] == True
    assert res['test_used'] == "D'Agostino-Pearson"

def test_check_normality_normal_data_small_sample():
    np.random.seed(42)
    data = np.random.normal(0, 1, 40)
    res = check_normality(data)
    assert res['test_used'] == "Shapiro-Wilk"
    assert res['is_normal'] == True

def test_proportion_test_significant():
    res = proportion_test(control_conversions=100, control_total=1000,
                          treatment_conversions=150, treatment_total=1000)
    assert res['significant'] == True
    assert res['absolute_difference'] > 0

def test_proportion_test_not_significant():
    res = proportion_test(control_conversions=100, control_total=1000,
                          treatment_conversions=101, treatment_total=1000)
    assert res['significant'] == False

def test_proportion_test_direction():
    res = proportion_test(control_conversions=150, control_total=1000,
                          treatment_conversions=100, treatment_total=1000)
    assert res['absolute_difference'] < 0

def test_continuous_test_normal_data():
    np.random.seed(42)
    control = np.random.normal(10, 2, 100)
    treatment = np.random.normal(12, 2, 100)
    res = continuous_test(control, treatment)
    assert res['test_used'] == "T-Test (Welch's)"
    assert res['significant'] == True
    assert res['absolute_difference'] > 0

def test_continuous_test_skewed_data():
    np.random.seed(42)
    control = np.random.exponential(1, 100)
    treatment = np.random.exponential(3, 100)
    res = continuous_test(control, treatment)
    assert res['test_used'] == "Mann-Whitney U"
    assert res['significant'] == True

def test_ols_regression():
    np.random.seed(42)
    df = pd.DataFrame({
        'y': np.random.normal(10, 2, 100),
        'x1': np.random.normal(5, 1, 100),
        'x2': np.random.randint(0, 2, 100)
    })
    res = ols_regression(df, 'y', ['x1', 'x2'])
    assert 'r_squared' in res
    assert 'params' in res
    assert 'p_values' in res

def test_correct_multiple_comparisons():
    p_values = [0.001, 0.01, 0.04, 0.1, 0.2]
    res_df = correct_multiple_comparisons(p_values, method='fdr_bh')
    assert isinstance(res_df, pd.DataFrame)
    assert 'original_p' in res_df.columns
    assert 'corrected_p' in res_df.columns
    assert 'reject_null' in res_df.columns
