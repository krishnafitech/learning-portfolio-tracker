import csv
from datetime import date
from pathlib import Path

from portfolio.cli import main
from portfolio.progress import build, suggest_next
from portfolio.validate import Lab, check_repo_url, validate_log

EX = Path(__file__).resolve().parents[1] / "examples"
LABS = [Lab("a1", "A1", "beginner"), Lab("a2", "A2", "beginner"), Lab("b1", "B1", "advanced")]
AS_OF = date(2026, 6, 30)


def row(learner="L001", lab="a1", d="2026-01-05", url="https://github.com/example-learner/lab01"):
    return {"learner_id": learner, "lab_id": lab, "completed_date": d, "repo_url": url}


def problems(rows):
    _, issues = validate_log(rows, LABS, AS_OF)
    return [i.problem for i in issues]


def test_valid_row_passes():
    entries, issues = validate_log([row()], LABS, AS_OF)
    assert len(entries) == 1 and not issues


def test_repo_url_rules():
    assert check_repo_url("https://github.com/example-learner/lab01") == ""
    assert check_repo_url("https://github.com/example-learner/lab01.git") == ""
    assert "start with" in check_repo_url("http://github.com/example-learner/lab01")
    assert "owner/repo" in check_repo_url("https://github.com/example-learner")
    assert "owner/repo" in check_repo_url("https://github.com/example-learner/lab01/tree/main")
    assert "owner/repo" in check_repo_url("https://github.com/-example/lab01")


def test_unknown_lab_bad_and_future_dates():
    msgs = problems([row(lab="zz"), row(d="2026-13-01"), row(d="2026/01/05"), row(d="2027-01-01")])
    assert any("unknown lab_id" in m for m in msgs)
    assert sum("not a valid" in m for m in msgs) == 2
    assert any("after 2026-06-30" in m for m in msgs)


def test_duplicates_and_names():
    msgs = problems([row(), row(d="2026-02-01"), row(learner="Jane Doe")])
    assert "duplicate of line 2" in msgs
    assert any("not a name" in m for m in msgs)


def test_next_lab_and_level_percent():
    assert suggest_next(LABS, set()).lab_id == "a1"
    assert suggest_next(LABS, {"a1"}).lab_id == "a2"
    assert suggest_next(LABS, {"a1", "a2"}).lab_id == "b1"
    assert suggest_next(LABS, {"a1", "a2", "b1"}) is None
    entries, issues = validate_log([row(), row(lab="b1")], LABS, AS_OF)
    p = build(LABS, entries, issues)[0]
    assert p["per_level"] == {"beginner": (1, 2), "advanced": (1, 1)}
    assert p["percent"] == 66.7


def test_learner_with_only_bad_rows_still_gets_page():
    entries, issues = validate_log([row(learner="L009", lab="zz")], LABS, AS_OF)
    p = build(LABS, entries, issues)
    assert p[0]["learner_id"] == "L009" and not p[0]["done"] and p[0]["issues"]


def test_example_end_to_end(tmp_path):
    args = [str(EX / "labs.csv"), str(EX / "log.csv"), "--as-of", "2026-06-30", "--out", str(tmp_path)]
    assert main(args) == 0
    assert main(args + ["--strict"]) == 1
    summary = {r["learner_id"]: r for r in csv.DictReader(open(tmp_path / "summary.csv"))}
    assert set(summary) == {"L001", "L002", "L003", "L004"}
    assert summary["L001"]["labs_done"] == "6" and summary["L001"]["next_lab"] == "lab06"
    page = (tmp_path / "learners" / "L003.md").read_text()
    assert "Rows to fix" in page and "unknown lab_id" in page
    issues = list(csv.DictReader(open(tmp_path / "issues.csv")))
    assert len(issues) == 6
