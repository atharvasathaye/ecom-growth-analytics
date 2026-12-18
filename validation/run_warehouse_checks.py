"""Rebuild the dbt project in BigQuery, run every test, and save the real figures.

Needs a working BigQuery login (see the Setup section of the README), the dbt profile
in ~/.dbt/profiles.yml, and requirements.txt installed. Writes to validation/results/:
  dbt_build.txt            full dbt build log (models and all tests)
  dbt_build_summary.md     pass / warn / fail count per test, with failing row counts
  warehouse_figures.md     the README's data figures, recomputed from the marts

Usage (from the repo root):
  python validation/run_warehouse_checks.py            # uses the profile's default target
  python validation/run_warehouse_checks.py --target prod
"""

import argparse
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DBT_DIR = ROOT / "dbt"
SQL_DIR = ROOT / "validation" / "sql"
OUT_DIR = ROOT / "validation" / "results"


def dbt(args: list, target: str | None) -> subprocess.CompletedProcess:
    cmd = ["dbt", *args] + (["--target", target] if target else [])
    return subprocess.run(cmd, cwd=DBT_DIR, capture_output=True, text=True)


def stamp() -> str:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    return f"- Run at: {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}\n- Commit: {commit}\n\n"


def build(target: str | None) -> None:
    subprocess.run(["dbt", "deps"], cwd=DBT_DIR, check=True)
    result = dbt(["build"], target)
    (OUT_DIR / "dbt_build.txt").write_text(result.stdout + result.stderr)

    run_results = json.loads((DBT_DIR / "target" / "run_results.json").read_text())
    tests = [r for r in run_results["results"] if r["unique_id"].startswith("test.")]
    statuses = Counter(r["status"] for r in tests)
    lines = ["# dbt build summary\n\n", stamp(),
             f"**Tests run: {len(tests)}** ({', '.join(f'{k}: {v}' for k, v in statuses.items())})\n\n",
             "| Test | Status | Failing rows |\n|---|---|---|\n"]
    for r in sorted(tests, key=lambda r: r["unique_id"]):
        name = r["unique_id"].split(".")[2]
        lines.append(f"| {name} | {r['status']} | {r.get('failures') or 0} |\n")
    (OUT_DIR / "dbt_build_summary.md").write_text("".join(lines))
    print(f"dbt build: {len(tests)} tests, {dict(statuses)}")


def show(sql: str, target: str | None) -> list:
    result = dbt(["show", "--inline", sql, "--output", "json", "--limit", "100", "--quiet"], target)
    if result.returncode != 0:
        raise RuntimeError(result.stdout + result.stderr)
    text = result.stdout
    return json.loads(text[text.index("{"):])["show"]


def figures(target: str | None) -> None:
    lines = ["# Warehouse figures\n\n", stamp()]
    for path in sorted(SQL_DIR.glob("*.sql")):
        rows = show(path.read_text(), target)
        lines.append(f"## {path.stem}\n\n")
        if rows:
            cols = list(rows[0])
            lines.append("| " + " | ".join(cols) + " |\n")
            lines.append("|" + "---|" * len(cols) + "\n")
            for row in rows:
                lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |\n")
        lines.append("\n")
    (OUT_DIR / "warehouse_figures.md").write_text("".join(lines))
    print("warehouse figures written")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", help="dbt target from profiles.yml")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build(args.target)
    figures(args.target)


if __name__ == "__main__":
    main()
