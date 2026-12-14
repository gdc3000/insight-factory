"""Shared by the run 2 evals: the approved tree after a run, and its nodes matched to the answer key's quantities by
the measures their metrics use, since the agent numbers the nodes."""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))
import tree as T  # noqa: E402
from session import RUNS, approved_metrics, metric_measures  # noqa: E402


def truth(company: str) -> dict:
    return json.loads((ROOT / "truth" / f"{company}.json").read_text())


def state_after(log: T.Log, run: int) -> T.State:
    """The tree with every decision on proposals from runs up to run."""
    decided = [p for p in log.proposals if p.get("status") == "approved" and p.get("origin") in {f"run {r}" for r in RUNS if r <= run}]
    return T.State(log, max(str(p["decided"]) for p in decided) if decided else None)


def node_quantities(state: T.State, log: T.Log, key: dict) -> dict[int, str]:
    """{node: quantity} for every measured node whose metric uses exactly a quantity's measures."""
    metrics = approved_metrics(log)
    by_measures = {frozenset(q["measures"]): name for name, q in key["quantities"].items() if q["measures"]}
    out = {}
    for n, x in state.nodes.items():
        if x.get("metric") in metrics:
            q = by_measures.get(frozenset(metric_measures(x["metric"], metrics)))
            if q:
                out[n] = q
    return out
