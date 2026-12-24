# learning-portfolio-tracker

Checks a log of the labs that learners have finished, then writes a progress page for each learner and one summary file.

It reads two CSV files you prepare. Learners are identified by ID only, such as L001. It does not connect to any system or open any address. Standard library only.

## What it checks

Each log row is checked for:

- Learner ID that looks like an ID (letters, digits, - or _), not a name
- Lab ID that is in the labs catalog
- Completed date in YYYY-MM-DD form that is a real date
- Completed date that is not after the `--as-of` date
- Repo address in the GitHub owner/repo form (it must start with the https GitHub prefix and have exactly an owner and a repository name)
- Duplicate rows for the same learner and lab (the later row is flagged)

Rows with a problem are left out of progress and listed in `issues.csv` and on the learner's page.

## What it writes

- `out/learners/<learner_id>.md`: labs done, percent done by level, a table of finished labs, the next suggested lab, and rows to fix.
- `out/summary.csv`: one row per learner with counts, percent done overall and by level, last completion date, next lab and number of rows to fix.
- `out/issues.csv`: every problem with its line number.

The next suggested lab is the first lab not done, taking levels in the order they first appear in the catalog.

## Install

```
pip install -e .
```

## Use

```
portfolio examples/labs.csv examples/log.csv --as-of 2026-06-30 --out out
```

Exit code is 0 even when rows have problems, so the pages are still written. Add `--strict` to exit with code 1 when any row has a problem. Without `--as-of`, today's date is used.

## Input files

Labs catalog CSV columns: `lab_id, title, level`

Learner log CSV columns: `learner_id, lab_id, completed_date, repo_url`

The files in `examples/` are invented sample data. The repo addresses in them are placeholders, and some rows are broken on purpose to show the checks.

## Tests

```
pip install pytest
pytest -q
```

## Limits

- It checks the form of each repo address only. It does not check that the repository exists or what is in it.
- One log row means one lab done. There is no scoring or review step.
- The level order comes from the catalog file, not from a fixed list.

## License

Copyright (c) 2026 Krishna Singh. All rights reserved.

You may read this code and run it for your own learning and evaluation. You may not redistribute it, sell it or reuse it in other software without written permission. See [LICENSE](LICENSE).
