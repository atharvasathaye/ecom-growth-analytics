import sys
import os
import pytest
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.experiment import power_analysis, generate_experiment_data, analyze_experiment, simulate_peeking_bias, diff_in_diff

def test_power_analysis_positive_integer():
    sample_size = power_analysis(baseline_conversion=0.10, mde=0.02)
    assert isinstance(sample_size, int)
    assert sample_size > 0

def test_power_analysis_mde_relationship():
    size_small_mde = power_analysis(baseline_conversion=0.10, mde=0.01)
    size_large_mde = power_analysis(baseline_conversion=0.10, mde=0.05)
    assert size_large_mde < size_small_mde

def test_power_analysis_daily_traffic():
    res = power_analysis(baseline_conversion=0.10, mde=0.02, daily_traffic=1000)
    assert isinstance(res, dict)
    assert 'sample_per_arm' in res
    assert 'runtime_days' in res
    assert res['runtime_days'] > 0

def test_generate_experiment_data():
    df = generate_experiment_data(sample_size=1000, baseline_conv=0.10, true_lift=0.05)
    assert len(df) == 2000
    assert 'user_id' in df.columns
    assert 'group' in df.columns
    assert 'converted' in df.columns
    assert (df['group'] == 'control').sum() == 1000
    assert (df['group'] == 'treatment').sum() == 1000

def test_generate_experiment_data_zero_lift():
    np.random.seed(42)
    df = generate_experiment_data(sample_size=10000, baseline_conv=0.10, true_lift=0.0)
    control_conv = df[df['group'] == 'control']['converted'].mean()
    treatment_conv = df[df['group'] == 'treatment']['converted'].mean()
    # Should be approx equal
    assert abs(control_conv - treatment_conv) < 0.02

def test_analyze_experiment_significant():
    df = pd.DataFrame({
        'group': ['control']*1000 + ['treatment']*1000,
        'converted': [1]*100 + [0]*900 + [1]*200 + [0]*800
    })
    res = analyze_experiment(df)
    assert res['significant'] == True

def test_analyze_experiment_not_significant():
    df = pd.DataFrame({
        'group': ['control']*1000 + ['treatment']*1000,
        'converted': [1]*100 + [0]*900 + [1]*100 + [0]*900
    })
    res = analyze_experiment(df)
    assert res['significant'] == False

def test_simulate_peeking_bias():
    res = simulate_peeking_bias(n_simulations=50, max_sample=1000, peek_interval=200)
    assert isinstance(res, pd.DataFrame)
    assert 'strategy' in res.columns
    assert 'false_positive_rate' in res.columns
    assert len(res) == 2 # Fixed vs Peeking

def test_diff_in_diff():
    # Setup known data where treatment increases post-period by 5
    df = pd.DataFrame({
        'group': ['control', 'control', 'treatment', 'treatment'] * 100,
        'period': ['pre', 'post', 'pre', 'post'] * 100,
        'metric': [10, 10, 10, 15] * 100
    })
    res = diff_in_diff(df, 'metric')
    assert 'did_estimate' in res
    assert 'p_value' in res
    assert abs(res['did_estimate'] - 5.0) < 0.1
