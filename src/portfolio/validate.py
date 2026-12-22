"""Read the labs catalog and the learner log, and check every row."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ID_PAT = re.compile(r"^[A-Za-z0-9_-]+$")
REPO_PAT = re.compile(r"^https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9._-]+?)(?:\.git)?/?$")
LOG_COLUMNS = ["learner_id", "lab_id", "completed_date", "repo_url"]
LAB_COLUMNS = ["lab_id", "title", "level"]


@dataclass
class Lab:
    lab_id: str
    title: str
    level: str


@dataclass
class Entry:
    learner_id: str
    lab_id: str
    completed: date
    repo_url: str


@dataclass
class Issue:
    line: int
    learner_id: str
    lab_id: str
    problem: str


def read_csv(path: str | Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _missing(rows: list[dict], cols: list[str]) -> list[str]:
    return [c for c in cols if rows and c not in rows[0]]


def parse_catalog(rows: list[dict]) -> tuple[list[Lab], list[str]]:
    miss = _missing(rows, LAB_COLUMNS)
    if miss:
        return [], [f"labs file missing columns: {', '.join(miss)}"]
    labs: list[Lab] = []
    errors: list[str] = []
    seen: set[str] = set()
    for n, r in enumerate(rows, start=2):
        lab_id = (r["lab_id"] or "").strip()
        level = (r["level"] or "").strip().lower()
        if not lab_id or not level:
            errors.append(f"labs line {n}: lab_id and level are required")
        elif lab_id in seen:
            errors.append(f"labs line {n}: lab_id {lab_id} appears more than once")
        else:
            seen.add(lab_id)
            labs.append(Lab(lab_id, (r["title"] or "").strip(), level))
    return labs, errors


def check_repo_url(url: str) -> str:
    """Return an empty string when the URL looks like a repository address, else the problem."""
    if not url.startswith("https://github.com/"):
        return "repo_url must start with https://github.com/"
    m = REPO_PAT.match(url)
    if not m or m.group(2) in {".", ".."} or m.group(1).endswith("-"):
        return "repo_url must look like https://github.com/owner/repo"
    return ""


def validate_log(rows: list[dict], labs: list[Lab], as_of: date) -> tuple[list[Entry], list[Issue]]:
    miss = _missing(rows, LOG_COLUMNS)
    if miss:
        return [], [Issue(1, "", "", f"log file missing columns: {', '.join(miss)}")]
    known = {lab.lab_id for lab in labs}
    entries: list[Entry] = []
    issues: list[Issue] = []
    seen: dict[tuple[str, str], int] = {}
    for n, r in enumerate(rows, start=2):
        learner = (r["learner_id"] or "").strip()
        lab_id = (r["lab_id"] or "").strip()
        text_date = (r["completed_date"] or "").strip()
        url = (r["repo_url"] or "").strip()
        problems = []
        if not ID_PAT.match(learner):
            problems.append("learner_id must be an ID such as L001, not a name")
        if lab_id not in known:
            problems.append(f"unknown lab_id '{lab_id}'")
        done: date | None = None
        try:
            done = date.fromisoformat(text_date)
            if len(text_date) != 10:
                raise ValueError
        except ValueError:
            problems.append(f"completed_date '{text_date}' is not a valid YYYY-MM-DD date")
            done = None
        if done and done > as_of:
            problems.append(f"completed_date {text_date} is after {as_of.isoformat()}")
        url_problem = check_repo_url(url)
        if url_problem:
            problems.append(url_problem)
        key = (learner, lab_id)
        if not problems and key in seen:
            problems.append(f"duplicate of line {seen[key]}")
        for p in problems:
            issues.append(Issue(n, learner, lab_id, p))
        if not problems and done is not None:
            seen[key] = n
            entries.append(Entry(learner, lab_id, done, url))
    return entries, issues
