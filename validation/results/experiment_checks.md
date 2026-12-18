# Experiment design and peeking simulation

- Run at: 2026-12-18 20:25 UTC
- Commit: 96ef717
- Python: 3.13.18

Inputs: baseline mobile checkout completion 29.8%, minimum detectable effect +3 percentage points, alpha 0.05, power 0.80, 218 users per day (both arms). These inputs are assumptions in the notebooks, not values computed here.

## Power analysis (src.experiment.power_analysis)

- Sample size per arm: **3,749**
- Total sample: 7,498
- Runtime at 218 users per day: **35 days**

## Peeking simulation (src.experiment.simulate_peeking_bias)

2,000 simulated A/A tests (no true effect), 3,749 users per arm, seed 0.

| Stopping rule | False positive rate |
|---|---|
| Fixed horizon, one test at the end | 5.0% |
| Stop at the first significant look, 4 looks (25/50/75/100%) | 14.3% |
| Stop at the first significant look, daily looks over 35 days | 30.5% |
