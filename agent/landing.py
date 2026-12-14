"""A run's data landing: what code raises before the agent starts, with no model call.

    uv run agent/agent.py trap 2 land       writes run2/land/; agent/approve.py trap ingest run2/land adds it to the log

Code marks unusual moves on every node by the spec's rule, at this run's data cut, and raises a question for each move
in a month this cut adds, unless the node already has an open question about a move. It raises a question for each node
behind its target at this cut and the one before; a target whose date has passed counts as behind when it was missed.
Questions show as asked by the data. moves.json keeps every node's scan for audit.
"""

import json
import pathlib
import sys

import yaml

import tree as T
from session import RUNS, Session
from testing import month_name

BEHIND = ("behind", "missed")


def pace_words(p: dict) -> str:
    return f"behind pace in {month_name(p['month'])}" if p["status"] == "behind" else f"missed its target in {month_name(p['month'])}"


def land(company: str, run_no: int, root: pathlib.Path, out: pathlib.Path) -> dict:
    if run_no < 2:
        sys.exit("Run 1's data are the first cut, so nothing lands before it.")
    s = Session(company, run_no, out, root)
    if not s.state.nodes:
        sys.exit("The approved tree is empty.")
    if any(r["run"] == run_no for r in s.log.runs):
        sys.exit(f"Run {run_no}'s data have already landed in the log.")
    prev = Session(company, run_no - 1, out, root)
    cur, before = s.node_values(), prev.node_values()
    S, landed = s.state, RUNS[run_no]["landed"]

    def answered(q):
        return (S.answers.get(q["id"]) or {}).get("state") == "answered"

    open_q = [q for q in s.log.questions if not answered(q)]
    move_open = {v for q in open_q if q.get("move") for v in q.get("about") or []}
    pace_open = {v for q in open_q if q.get("pace") for v in q.get("about") or []}
    described = {(S.research(r)["describes"]["node"], str(S.research(r)["describes"]["month"]))
                 for r in S.current() if S.research(r).get("describes")}
    nid, questions, scan = s.log.next_id("Q"), [], {}
    for n in S.order:
        x, mv = S.nodes[n], cur.moves(n)
        if mv is None:
            scan[n] = {"name": x["name"], "measured": False}
            continue
        scan[n] = {"name": x["name"], "series": cur.twins.get(n, x["metric"]), "too_little": mv["too_little"], "marks": mv["list"]}
        for m in mv["list"]:
            if m["month"] <= prev.through or (n, m["month"]) in described or n in move_open:
                continue
            questions.append({"id": f"Q{nid}", "text": f"Why did {x['name']} {'jump' if m['up'] else 'drop'} in {month_name(m['month'])}?",
                              "asked_by": "data", "date": landed, "about": [n], "move": m["month"]})
            nid += 1
            move_open.add(n)
    pace = {}
    for n in S.targets:
        a, b = before.pace(n), cur.pace(n)
        pace[n] = {"name": S.nodes[n]["name"], prev.through: a and a["status"], s.through: b and b["status"]}
        if a and b and a["status"] in BEHIND and b["status"] in BEHIND and n not in pace_open:
            questions.append({"id": f"Q{nid}", "text": f"What's holding back {S.nodes[n]['name']}? It was {pace_words(a)} and "
                                                       f"{pace_words(b)}.", "asked_by": "data", "date": landed, "about": [n],
                              "pace": [prev.through, s.through]})
            nid += 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "questions.yaml").write_text(f"# The questions run {run_no}'s data raise, asked by the data, before the agent starts.\n"
                                        + (T.dump(questions) if questions else "[]\n"))
    (out / "run.yaml").write_text(yaml.safe_dump(s.run, sort_keys=False))
    (out / "moves.json").write_text(json.dumps({"through": s.through, "previous_cut": prev.through, "moves": scan, "pace": pace},
                                               indent=1, ensure_ascii=False) + "\n")
    return {"company": company, "run": run_no, "phase": "land", "questions": [q["id"] for q in questions],
            "moves": {n: [m["month"] for m in v.get("marks") or []] for n, v in scan.items() if v.get("marks")}}
