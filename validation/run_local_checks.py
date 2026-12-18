"""Rerun every check in this project that needs no warehouse login.

Writes plain-text results to validation/results/:
  dbt_test_inventory.md   every dbt test defined in the project, from dbt parse
  pytest.txt              unit test output for src/
  experiment_checks.md    power analysis and peeking simulation from src/experiment.py

Usage (from the repo root, with requirements.txt installed):
  python validation/run_local_checks.py
  python validation/run_local_checks.py --manifest path/to/manifest.json
"""

import argparse
import json
import platform
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DBT_DIR = ROOT / "dbt"
OUT_DIR = ROOT / "validation" / "results"

# A profile that lets dbt parse the project without connecting to BigQuery.
PARSE_ONLY_PROFILE = """ecom_analytics:
  target: ci
  outputs:
    ci:
      type: bigquery
      method: oauth
      project: parse-only
      dataset: dbt_ci
      threads: 1
"""


def header(title: str) -> str:
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip() or "unknown"
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return (
        f"# {title}\n\n"
        f"- Run at: {stamp}\n"
        f"- Commit: {commit}\n"
        f"- Python: {platform.python_version()}\n\n"
    )


def parse_dbt_project() -> Path:
    """Run dbt deps and dbt parse with a parse-only profile; return the manifest path."""
    with tempfile.TemporaryDirectory() as profiles_dir:
        Path(profiles_dir, "profiles.yml").write_text(PARSE_ONLY_PROFILE)
        for cmd in (["dbt", "deps"], ["dbt", "parse"]):
            subprocess.run(cmd + ["--profiles-dir", profiles_dir], cwd=DBT_DIR, check=True)
    return DBT_DIR / "target" / "manifest.json"


def dbt_test_inventory(manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text())
    tests = [n for n in manifest["nodes"].values() if n["resource_type"] == "test"]
    by_type = Counter(n.get("test_metadata", {}).get("name", "singular") for n in tests)
    by_model = defaultdict(list)
    for n in tests:
        model = n.get("attached_node")
        model = model.split(".")[-1] if model else "(singular test)"
        column = n.get("column_name") or ("" if n.get("attached_node") else n["name"])
        kind = n.get("test_metadata", {}).get("name", "singular")
        severity = n.get("config", {}).get("severity", "ERROR")
        by_model[model].append((kind, column, n["name"], severity))

    lines = [header("dbt test inventory")]
    lines.append(f"dbt version: {manifest['metadata'].get('dbt_version')}\n\n")
    lines.append(f"**Tests defined: {len(tests)}**\n\n")
    lines.append("| Test type | Count |\n|---|---|\n")
    for kind, count in by_type.most_common():
        lines.append(f"| {kind} | {count} |\n")
    lines.append("\n| Model | Test | Column | Severity |\n|---|---|---|---|\n")
    for model in sorted(by_model):
        for kind, column, name, severity in sorted(by_model[model]):
            lines.append(f"| {model} | {kind} | {column} | {severity} |\n")
    lines.append(
        "\nThis lists what is defined. Whether each test passes needs the warehouse run "
        "(validation/run_warehouse_checks.py).\n"
    )
    (OUT_DIR / "dbt_test_inventory.md").write_text("".join(lines))
    return {"total": len(tests), "by_type": dict(by_type)}


def run_pytest() -> str:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests"], cwd=ROOT, capture_output=True, text=True
    )
    (OUT_DIR / "pytest.txt").write_text(result.stdout + result.stderr)
    return result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no output"


def experiment_checks() -> dict:
    sys.path.insert(0, str(ROOT))
    from src.experiment import power_analysis, simulate_peeking_bias

    baseline, mde, traffic = 0.298, 0.03, 218
    design = power_analysis(baseline_rate=baseline, mde=mde, alpha=0.05, power=0.80,
                            daily_traffic=traffic)
    n = design["sample_per_arm"]
    days = design["runtime_days"]

    four_looks = simulate_peeking_bias(n_per_arm=n, baseline_rate=baseline, true_lift=0.0,
                                       n_simulations=2000, seed=0)
    daily_looks = simulate_peeking_bias(n_per_arm=n, baseline_rate=baseline, true_lift=0.0,
                                        n_simulations=2000, seed=0,
                                        peek_days=[d / days for d in range(1, days + 1)])

    def rate(df, strategy):
        return float(df.loc[df["strategy"] == strategy, "false_positive_rate"].iloc[0])

    res = {
        "sample_per_arm": n,
        "runtime_days": days,
        "fpr_fixed": rate(daily_looks, "fixed_horizon"),
        "fpr_four_looks": rate(four_looks, "peek_any"),
        "fpr_daily_looks": rate(daily_looks, "peek_any"),
    }

    text = header("Experiment design and peeking simulation")
    text += (
        "Inputs: baseline mobile checkout completion 29.8%, minimum detectable effect "
        "+3 percentage points, alpha 0.05, power 0.80, 218 users per day (both arms). "
        "These inputs are assumptions in the notebooks, not values computed here.\n\n"
        "## Power analysis (src.experiment.power_analysis)\n\n"
        f"- Sample size per arm: **{n:,}**\n"
        f"- Total sample: {design['total_sample']:,}\n"
        f"- Runtime at 218 users per day: **{days} days**\n\n"
        "## Peeking simulation (src.experiment.simulate_peeking_bias)\n\n"
        f"2,000 simulated A/A tests (no true effect), {n:,} users per arm, seed 0.\n\n"
        "| Stopping rule | False positive rate |\n|---|---|\n"
        f"| Fixed horizon, one test at the end | {res['fpr_fixed']:.1%} |\n"
        f"| Stop at the first significant look, 4 looks (25/50/75/100%) | {res['fpr_four_looks']:.1%} |\n"
        f"| Stop at the first significant look, daily looks over {days} days | {res['fpr_daily_looks']:.1%} |\n"
    )
    (OUT_DIR / "experiment_checks.md").write_text(text)
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", type=Path, help="use an existing dbt manifest.json")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = args.manifest or parse_dbt_project()
    inventory = dbt_test_inventory(manifest)
    pytest_line = run_pytest()
    exp = experiment_checks()

    print(f"dbt tests defined: {inventory['total']} {inventory['by_type']}")
    print(f"pytest: {pytest_line}")
    print(f"power analysis: {exp['sample_per_arm']} per arm, {exp['runtime_days']} days")
    print(f"peeking FPR: fixed {exp['fpr_fixed']:.1%}, 4 looks {exp['fpr_four_looks']:.1%}, "
          f"daily {exp['fpr_daily_looks']:.1%}")


if __name__ == "__main__":
    main()
