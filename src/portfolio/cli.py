"""Validate a learner lab log and write progress pages and a summary."""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from .progress import build, pct, to_markdown
from .validate import parse_catalog, read_csv, validate_log


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="portfolio", description=__doc__)
    p.add_argument("labs", help="labs catalog CSV: lab_id, title, level")
    p.add_argument("log", help="learner log CSV: learner_id, lab_id, completed_date, repo_url")
    p.add_argument("--as-of", help="dates after this are future dates (YYYY-MM-DD, default today)")
    p.add_argument("--out", default="out")
    p.add_argument("--strict", action="store_true", help="exit with code 1 if any row has a problem")
    a = p.parse_args(argv)

    try:
        as_of = date.fromisoformat(a.as_of) if a.as_of else date.today()
        labs, cat_errors = parse_catalog(read_csv(a.labs))
        log_rows = read_csv(a.log)
    except (ValueError, OSError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    if cat_errors:
        for e in cat_errors:
            print(f"ERROR {e}", file=sys.stderr)
        return 2
    entries, issues = validate_log(log_rows, labs, as_of)
    progress = build(labs, entries, issues)

    out = Path(a.out)
    (out / "learners").mkdir(parents=True, exist_ok=True)
    levels = list(progress[0]["per_level"]) if progress else []
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["learner_id", "labs_done", "total_labs", "percent_done"]
                   + [f"pct_{lv}" for lv in levels] + ["last_completed", "next_lab", "rows_to_fix"])
        for pr in progress:
            last = pr["entries"][-1].completed.isoformat() if pr["entries"] else ""
            w.writerow([pr["learner_id"], len(pr["done"]), len(labs), pr["percent"]]
                       + [pct(*pr["per_level"][lv]) for lv in levels]
                       + [last, pr["next"].lab_id if pr["next"] else "", len(pr["issues"])])
            (out / "learners" / f"{pr['learner_id']}.md").write_text(to_markdown(pr, labs), encoding="utf-8")
    with open(out / "issues.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["line", "learner_id", "lab_id", "problem"])
        for i in issues:
            w.writerow([i.line, i.learner_id, i.lab_id, i.problem])
    for i in issues:
        print(f"line {i.line}: {i.problem}")
    print(f"{len(progress)} learners, {len(entries)} valid rows, {len(issues)} problems -> {out}")
    return 1 if a.strict and issues else 0


if __name__ == "__main__":
    sys.exit(main())
