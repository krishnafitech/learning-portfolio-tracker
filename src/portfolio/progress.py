"""Build per-learner progress from valid entries."""
from __future__ import annotations

from collections import defaultdict

from .validate import Entry, Issue, Lab


def level_order(labs: list[Lab]) -> list[str]:
    order: list[str] = []
    for lab in labs:
        if lab.level not in order:
            order.append(lab.level)
    return order


def suggest_next(labs: list[Lab], done: set[str]) -> Lab | None:
    """First lab not done, taking levels in catalog order, then catalog order within a level."""
    levels = level_order(labs)
    for lab in sorted(labs, key=lambda x: levels.index(x.level)):
        if lab.lab_id not in done:
            return lab
    return None


def build(labs: list[Lab], entries: list[Entry], issues: list[Issue]) -> list[dict]:
    levels = level_order(labs)
    by_learner: dict[str, list[Entry]] = defaultdict(list)
    for e in entries:
        by_learner[e.learner_id].append(e)
    issue_map: dict[str, list[Issue]] = defaultdict(list)
    for i in issues:
        if i.learner_id:
            issue_map[i.learner_id].append(i)
    learners = sorted(set(by_learner) | set(issue_map))
    result = []
    for lid in learners:
        done_entries = sorted(by_learner.get(lid, []), key=lambda e: e.completed)
        done = {e.lab_id for e in done_entries}
        per_level = {}
        for lv in levels:
            total = sum(1 for lab in labs if lab.level == lv)
            got = sum(1 for lab in labs if lab.level == lv and lab.lab_id in done)
            per_level[lv] = (got, total)
        nxt = suggest_next(labs, done)
        result.append({
            "learner_id": lid,
            "entries": done_entries,
            "done": done,
            "per_level": per_level,
            "percent": round(100 * len(done) / len(labs), 1) if labs else 0.0,
            "next": nxt,
            "issues": issue_map.get(lid, []),
        })
    return result


def pct(got: int, total: int) -> float:
    return round(100 * got / total, 1) if total else 0.0


def to_markdown(p: dict, labs: list[Lab]) -> str:
    titles = {lab.lab_id: lab for lab in labs}
    lines = [f"# Progress for {p['learner_id']}", "",
             f"Labs done: {len(p['done'])} of {len(labs)} ({p['percent']}%)", "", "## By level", ""]
    for lv, (got, total) in p["per_level"].items():
        lines.append(f"- {lv}: {got} of {total} ({pct(got, total)}%)")
    lines += ["", "## Done", ""]
    if p["entries"]:
        lines += ["| Lab | Title | Level | Completed | Repo |", "|---|---|---|---|---|"]
        for e in p["entries"]:
            lab = titles[e.lab_id]
            lines.append(f"| {e.lab_id} | {lab.title} | {lab.level} | {e.completed.isoformat()} | {e.repo_url} |")
    else:
        lines.append("No valid entries yet.")
    nxt = p["next"]
    lines += ["", "## Next suggested lab", "",
              f"{nxt.lab_id}: {nxt.title} ({nxt.level})" if nxt else "All labs done."]
    if p["issues"]:
        lines += ["", "## Rows to fix", ""]
        lines += [f"- line {i.line} ({i.lab_id or 'no lab'}): {i.problem}" for i in p["issues"]]
    return "\n".join(lines) + "\n"
