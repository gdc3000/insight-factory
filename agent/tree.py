"""The tree as the proposal log holds it: replay, levels, what a target rests on, deciders, pace, unusual moves,
reconciliation, the constraint chain, and the agent's queue.

These follow the same rules as the views (web/src/model/model.js), so the agent's tools, the approve command, the
evals, and the MCP server compute what the views show; server/check_parity.py checks that they do. The log lives in <root>/tree/: proposals.yaml, questions.yaml, runs.yaml,
and research/R<n>/research.yaml. <root> is trees/<company>, or a scratch copy for the evals.
"""

import copy
import json
import math
import pathlib
import re

import yaml

import formula as F

LEADERSHIP = "Leadership"
METHOD_RUNG = {"Correlation": 1, "Interviews": 1, "Comparison within groups": 2, "Partial correlation": 2,
               "Regression with controls": 2, "Difference in differences": 3, "Regression discontinuity": 3,
               "Randomized experiment": 4, "Description": 0}
LEVELS = ["untested", "observed", "adjusted", "quasi-experiment", "experiment"]
TOLERANCE = 0.005  # a formula reconciles when every month is within this, in display units ($5k, 0.005 pts)
MONTH_ONE = "2024-01"  # month 1 of the demo: the views' charts and the unusual-move rule start here
MOVE_SPREAD = 1.4826  # scales the median absolute deviation to match a standard deviation
MOVE_HISTORY = 12  # earlier changes the unusual-move rule needs before it checks a month
HEADS = {
    "proposals.yaml": "# The proposal log: every change anyone decides, in order. It is the only copy of the tree.\n",
    "questions.yaml": "# Questions as asked. Rank and answers come through the proposal log.\n",
    "runs.yaml": "# Runs: when each run's data landed, the company date of the run, and its last month of data.\n",
}


def mi(ym: str) -> int:
    y, m = map(int, str(ym).split("-")[:2])
    return y * 12 + m - 1


def dump(x) -> str:
    return yaml.safe_dump(x, sort_keys=False, allow_unicode=True, width=110)


class Log:
    """The records under <root>/tree, as written."""

    def __init__(self, root: pathlib.Path):
        self.root = pathlib.Path(root)
        self.dir = self.root / "tree"

        def load(name):
            p = self.dir / name
            return (yaml.safe_load(p.read_text()) or []) if p.exists() else []

        self.proposals: list[dict] = load("proposals.yaml")
        self.questions: list[dict] = load("questions.yaml")
        self.runs: list[dict] = load("runs.yaml")
        self.research: dict[str, dict] = {}
        rdir = self.dir / "research"
        if rdir.exists():
            for d in sorted(rdir.iterdir(), key=lambda p: int(p.name[1:]) if p.name[1:].isdigit() else 0):
                f = d / "research.yaml"
                if f.exists():
                    self.research[d.name] = yaml.safe_load(f.read_text())

    def save(self) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        for name, data in (("proposals.yaml", self.proposals), ("questions.yaml", self.questions), ("runs.yaml", self.runs)):
            (self.dir / name).write_text(HEADS[name] + (dump(data) if data else "[]\n"))

    def next_id(self, prefix: str) -> int:
        """The next unused number for P, R, I, or Q. Numbers are never reused, rejected proposals included."""
        if prefix == "P":
            used = [p["id"] for p in self.proposals]
        elif prefix == "R":
            used = list(self.research)
        elif prefix == "Q":
            used = [q["id"] for q in self.questions]
        else:
            used = [c["add_initiative"]["initiative"] for p in self.proposals for c in p["changes"] if "add_initiative" in c]
        nums = [int(x[1:]) for x in used if re.fullmatch(prefix + r"\d+", str(x))]
        return max(nums, default=0) + 1

    def proposal(self, pid: str) -> dict:
        for p in self.proposals:
            if p["id"] == pid:
                return p
        raise KeyError(pid)


class State:
    """The tree after replaying approved proposals, in log order, decided on or before a date (all of them by default)."""

    def __init__(self, log: Log, date: str | None = None):
        self.log = log
        self.nodes: dict[int, dict] = {}
        self.order: list[int] = []
        self.targets: dict[int, dict] = {}
        self.drivers: dict[str, dict] = {}
        self.accepted: list[str] = []
        self.inits: dict[str, dict] = {}
        self.closed: set[str] = set()
        self.answers: dict[str, dict] = {}
        self.ranks: dict[str, int] = {}
        # Whether every formula node n sits in reconciles on the tree `after`, for the decider of a metric change.
        # Set by whoever holds the metric values (the test run, the approve command); without it, Leadership decides.
        self.reconciles = None
        for p in log.proposals:
            if p.get("status") == "approved" and (date is None or str(p.get("decided")) <= date):
                self.apply(p["changes"])

    def copy(self) -> "State":
        s = copy.copy(self)
        for k in ("nodes", "targets", "drivers", "inits", "answers", "ranks"):
            setattr(s, k, copy.deepcopy(getattr(self, k)))
        s.order, s.accepted, s.closed = list(self.order), list(self.accepted), set(self.closed)
        return s

    def apply(self, changes: list[dict]) -> None:
        for c in changes:
            if "add_node" in c:
                x = c["add_node"]
                self.nodes[x["node"]] = dict(x)
                if x["node"] not in self.order:
                    self.order.append(x["node"])
            elif "change_node" in c:
                x = c["change_node"]
                node = self.nodes[x["node"]]
                node.update({k: v for k, v in x.items() if k != "node"})
                if x.get("metric"):
                    node.pop("needs", None)
            elif "add_driver" in c:
                x = c["add_driver"]
                a, b = map(int, x["driver"].split("→"))
                self.drivers[x["driver"]] = {"from": a, "to": b, "statement": x["statement"], "sign": x["sign"]}
            elif "set_target" in c:
                self.targets[c["set_target"]["node"]] = dict(c["set_target"])
            elif "clear_target" in c:
                self.targets.pop(c["clear_target"]["node"], None)
            elif "accept_research" in c:
                self.accepted.append(c["accept_research"]["research"])
            elif "add_initiative" in c:
                self.inits[c["add_initiative"]["initiative"]] = dict(c["add_initiative"])
            elif "close_initiative" in c:
                self.closed.add(c["close_initiative"]["initiative"])
            elif "answer_question" in c:
                self.answers[c["answer_question"]["question"]] = dict(c["answer_question"])
            elif "rank_questions" in c:
                self.ranks.update(c["rank_questions"])
            else:
                raise ValueError(f"Unknown change: {c}")

    # ---------- Structure ----------
    def goal(self) -> int | None:
        return next((n for n, x in self.nodes.items() if x.get("goal")), None)

    def formula_links(self) -> list[tuple[int, int]]:
        """(child, parent) for every term of every formula."""
        return [(t, p) for p, x in self.nodes.items() if x.get("formula") for t in F.terms(x["formula"])]

    def feeds(self, n: int) -> list[int]:
        """The nodes n feeds directly: through formulas and through drivers."""
        out = [p for c, p in self.formula_links() if c == n]
        out += [d["to"] for d in self.drivers.values() if d["from"] == n]
        return list(dict.fromkeys(out))

    def measured(self, n: int) -> bool:
        return bool(self.nodes.get(n, {}).get("metric"))

    # ---------- Research and levels ----------
    def research(self, rid: str) -> dict:
        return self.log.research[rid]

    def current(self) -> list[str]:
        """Accepted research that no other accepted research replaces."""
        replaced = {self.research(r).get("replaces") for r in self.accepted}
        return [r for r in self.accepted if r not in replaced]

    def level(self, d: str) -> dict | None:
        if d not in self.drivers:
            return None
        f = a = n = 0
        for r in self.current():
            for t in self.research(r).get("tests") or []:
                if t["driver"] != d:
                    continue
                g, n = METHOD_RUNG[self.research(r)["method"]], n + 1
                if t["direction"] == "for":
                    f = max(f, g)
                elif t["direction"] == "against":
                    a = max(a, g)
        if not f and not a:
            return {"key": "untested", "rung": 0, "dir": "none", "n": n}
        if a and a >= f:
            return {"key": "against", "rung": a, "dir": "against", "n": n}
        return {"key": LEVELS[f], "rung": f, "dir": "for", "n": n}

    def weak_score(self, d: str) -> int:
        v = self.level(d)
        if not v:
            return 1
        return 0 if v["key"] == "against" else 1 + v["rung"]

    def paths_to_goal(self, n: int) -> list[dict]:
        goal, out = self.goal(), []
        links = self.formula_links()

        def walk(k, path, ds):
            if k == goal:
                out.append({"path": path, "drivers": ds})
                return
            for c, p in links:
                if c == k and p not in path:
                    walk(p, path + [p], ds)
            for key, d in self.drivers.items():
                if d["from"] == k and d["to"] not in path:
                    walk(d["to"], path + [d["to"]], ds + [key])

        walk(n, [n], [])
        return out

    def rests_on(self, n: int) -> dict | None:
        """The strongest path from n to the goal, flagged at its weakest driver, as the views compute it."""
        if n == self.goal():
            return None
        best = None
        for p in self.paths_to_goal(n):
            w = min(p["drivers"], key=self.weak_score) if p["drivers"] else None
            score = self.weak_score(w) if w else 99
            if not best or score > best["score"] or (score == best["score"] and len(p["path"]) < len(best["path"])):
                best = {"path": p["path"], "drivers": p["drivers"], "weakest": w, "score": score}
        if not best:
            return None
        best["against"] = bool(best["weakest"]) and self.level(best["weakest"])["key"] == "against"
        return best

    def commitments_on(self, d: str) -> list[str]:
        """The targets and business initiatives that rest on driver d."""
        out = []
        for n in self.targets:
            r = self.rests_on(n)
            if r and d in r["drivers"]:
                out.append(f"target {n}")
        for i, x in self.inits.items():
            if x.get("kind") == "business" and i not in self.closed:
                for n in x.get("moves") or []:
                    r = self.rests_on(n)
                    if r and d in r["drivers"]:
                        out.append(f"initiative {i}")
                        break
        return out

    # ---------- Deciders ----------
    def owners(self, nodes) -> str:
        names = list(dict.fromkeys(self.nodes[n]["owner"] for n in nodes if n in self.nodes))
        return " and ".join(names)

    def touches_top(self, n: int) -> bool:
        g = self.goal()
        return n == g or g in self.feeds(n)


def formulas_with(state: State, n: int) -> list[int]:
    """The nodes whose formula reads node n, lagged or not, and n itself when it has a formula."""
    out = [p for p, x in state.nodes.items() if x.get("formula") and n in F.refs(x["formula"])[0]]
    return out + [n] if state.nodes.get(n, {}).get("formula") and n not in out else out


def delivered(state: State) -> set[str]:
    """Initiatives delivered: a research initiative when current research names it, a data initiative when every node
    it makes measurable has a metric. Closed ones count too."""
    out = set(state.closed)
    for r in state.current():
        if state.research(r).get("delivers"):
            out.add(state.research(r)["delivers"])
    for i, x in state.inits.items():
        if x.get("kind") == "data" and x.get("measures") and all(state.measured(n) for n in x["measures"]):
            out.add(i)
    return out


def node_ref(x):
    """A node number, or None for a driver or question id."""
    if isinstance(x, int):
        return x
    return int(x) if str(x).isdigit() else None


def change_deciders(before: State, after: State, c: dict) -> set[str]:
    """Who decides one change, by the spec's Changes table. before is the tree without the proposal, after with it."""
    if "add_node" in c or "retire_node" in c:
        return {LEADERSHIP}
    if "change_node" in c:
        x = c["change_node"]
        if set(x) <= {"node", "metric"} and before.reconciles and before.reconciles(after, x["node"]):
            return {after.nodes[x["node"]]["owner"]}
        return {LEADERSHIP}
    if "add_driver" in c:
        d = after.drivers[c["add_driver"]["driver"]]
        return {after.nodes[d["to"]]["owner"]}
    if "set_target" in c or "clear_target" in c:
        n = (c.get("set_target") or c.get("clear_target"))["node"]
        if after.touches_top(n):
            return {LEADERSHIP}
        return {after.owners(after.feeds(n)) or after.nodes[n]["owner"]}
    if "accept_research" in c:
        r = after.research(c["accept_research"]["research"])
        out = set()
        if r.get("describes"):
            out.add(after.nodes[r["describes"]["node"]]["owner"])
        for t in r.get("tests") or []:
            d = t["driver"]
            if before.weak_score(d) > after.weak_score(d) and before.commitments_on(d):
                out.add(LEADERSHIP)
            else:
                out.add(after.nodes[after.drivers[d]["to"]]["owner"])
        return out
    if "add_initiative" in c or "close_initiative" in c:
        i = (c.get("add_initiative") or c.get("close_initiative"))["initiative"]
        x = after.inits.get(i) or before.inits.get(i)
        nodes = [node_ref(n) for k in ("moves", "measures", "fixes") for n in x.get(k) or []]
        for a in x.get("answers") or []:
            if a in after.drivers:
                nodes.append(after.drivers[a]["to"])
            else:
                q = next((q for q in after.log.questions if q["id"] == a), None)
                for ab in (q or {}).get("about") or []:
                    nodes.append(after.drivers[ab]["to"] if ab in after.drivers else node_ref(ab))
        nodes = [n for n in nodes if n is not None]
        if any(after.touches_top(n) for n in nodes):
            return {LEADERSHIP}
        return {after.owners(nodes)}
    if "answer_question" in c:
        out = set()
        for rid in c["answer_question"].get("cites") or []:
            out |= change_deciders(before, after, {"accept_research": {"research": rid}})
        return out or {LEADERSHIP}
    if "rank_questions" in c:
        return {LEADERSHIP}
    raise ValueError(f"Unknown change: {c}")


def proposal_decider(before: State, changes: list[dict]) -> tuple[str, dict]:
    """The one decider a set of changes needs, from the tree as it stands. Leadership takes a proposal when any change
    needs it; two different owners can't share one. Returns the decider and each change's own deciders."""
    after = before.copy()
    after.apply(changes)
    each = {i: change_deciders(before, after, c) for i, c in enumerate(changes)}
    names = set().union(*each.values()) if each else set()
    if LEADERSHIP in names:
        return LEADERSHIP, each
    if len(names) == 1:
        return next(iter(names)), each
    raise ValueError("needs more than one decider: " + "; ".join(sorted(names)))


def lane(decider: str) -> str:
    return "Leadership review" if decider == LEADERSHIP else "Owner review"


def check_applies(before: State, changes: list[dict]) -> list[str]:
    """Why a proposal's changes can't apply to the tree as it stands, if they can't."""
    missing = [c["change_node"]["node"] for c in changes if "change_node" in c and c["change_node"]["node"] not in before.nodes]
    if missing:
        return [f"a metric change on node(s) {missing}, which aren't in the tree"]
    after = before.copy()
    after.apply(changes)
    problems = []
    for c in changes:
        if "add_node" in c and c["add_node"].get("formula"):
            missing = sorted(n for n in F.refs(c["add_node"]["formula"])[0] if n not in after.nodes)
            if missing:
                problems.append(f"node {c['add_node']['node']}'s formula uses nodes not in the tree: {missing}")
        if "add_driver" in c:
            d = after.drivers[c["add_driver"]["driver"]]
            missing = [n for n in (d["from"], d["to"]) if n not in after.nodes]
            if missing:
                problems.append(f"driver {c['add_driver']['driver']} joins nodes not in the tree: {missing}")
        if "set_target" in c and c["set_target"]["node"] not in after.nodes:
            problems.append(f"target on node {c['set_target']['node']}, which isn't in the tree")
        if "accept_research" in c:
            rid = c["accept_research"]["research"]
            if rid not in after.log.research:
                problems.append(f"{rid} has no record in tree/research")
            else:
                for t in after.research(rid).get("tests") or []:
                    if t["driver"] not in after.drivers:
                        problems.append(f"{rid} tests {t['driver']}, which isn't in the tree")
    return problems


# ---------- Pace, the constraint chain, and the queue ----------
def months(first: str, last: str) -> list[str]:
    out, m = [], first
    while m <= last:
        out.append(m)
        m = F.shift(m, 1)
    return out


def median(xs: list[float]) -> float:
    s, n = sorted(xs), len(xs)
    return s[(n - 1) // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def marks(series: dict[str, float | None], first: str, through: str) -> list[dict]:
    """The unusual-move rule, as the views' movesOf has it: a month whose change sits more than three times the usual
    spread from the median change of all earlier months. The spread is the median absolute deviation, scaled to a
    standard deviation. The rule needs 12 earlier changes, and a month with no value (not complete yet) has no change."""
    ms = months(first, through)
    v = [series.get(m) for m in ms]
    d = {i: v[i] - v[i - 1] for i in range(1, len(v)) if v[i] is not None and v[i - 1] is not None}
    out = []
    for t in sorted(d):
        past = [d[i] for i in sorted(d) if i < t]
        if len(past) < MOVE_HISTORY:
            continue
        med = median(past)
        spread = MOVE_SPREAD * median([abs(x - med) for x in past])
        if abs(d[t] - med) > 3 * spread:
            out.append({"month": ms[t], "change": d[t], "median": med, "spread": spread, "up": d[t] > med})
    return out


MONTHLY = " monthly"  # suffix for the monthly series behind a trailing metric, in Values built from the export


def load_export(root: pathlib.Path) -> dict[str, dict]:
    """The metric files agent/export_metrics.py wrote to <root>/metrics, by metric name."""
    return {d["name"]: d for d in (json.loads(p.read_text()) for p in sorted((pathlib.Path(root) / "metrics").glob("*.json")))}


class Values:
    """Node and metric values at a data cut, in display units: {metric: {YYYY-MM: value}}. A quarter sits at its last month.

    defs holds the metric definitions, for each node's grain. twins maps a node measured over a trailing window to the
    series of the monthly measure it sums, which the unusual-move rule runs on. incomplete maps a metric to the months
    at the end of a cut that aren't complete yet, for values exported from a later cut, where those months are filled."""

    def __init__(self, state: State, series: dict[str, dict[str, float | None]], through: str,
                 defs: dict[str, dict] | None = None, twins: dict[int, str] | None = None,
                 incomplete: dict[str, int] | None = None):
        self.state, self.series, self.through = state, series, through
        self.defs, self.twins, self.incomplete = defs or {}, twins or {}, incomplete or {}

    @classmethod
    def from_export(cls, state: State, metrics: dict[str, dict], through: str) -> "Values":
        """Values at the cut through from the exported metric files (load_export), as the views read them: the latest
        run's values serve every earlier cut, and each metric stops its incomplete months short of the cut."""
        series, defs, twins, incomplete = {}, {}, {}, {}
        for name, m in metrics.items():
            series[name] = m["values"]
            defs[name] = {"label": m["label"], "config": {"meta": {"format": m["format"], "unit": m["unit"], "grain": m["grain"]}}}
            incomplete[name] = m.get("incomplete_months", 0)
            if m.get("monthly"):
                series[name + MONTHLY] = m["monthly"]
        for n, x in state.nodes.items():
            if metrics.get(x.get("metric"), {}).get("monthly"):
                twins[n] = x["metric"] + MONTHLY
        return cls(state, series, str(through), defs, twins, incomplete)

    def metric(self, name: str, month: str):
        return self.series.get(name, {}).get(month)

    def node(self, n: int, month: str):
        m = self.state.nodes.get(n, {}).get("metric")
        return self.metric(m, month) if m else None

    def cut(self, m: str) -> str:
        """The last month metric m can show at this cut: the cut itself, less the months not complete yet."""
        return F.shift(self.through, -self.incomplete[m]) if self.incomplete.get(m) else self.through

    def last_month(self, n: int) -> str | None:
        m = self.state.nodes.get(n, {}).get("metric")
        ps = [p for p, v in self.series.get(m, {}).items() if v is not None and p <= self.cut(m)] if m else []
        return max(ps) if ps else None

    def pace(self, n: int) -> dict | None:
        """Where node n's target says it should be at its latest month, as the views' paceOf has it."""
        t, lm = self.state.targets.get(n), self.last_month(n)
        if not t or not lm:
            return None
        start = self.node(n, str(t["from"]))
        if start is None:
            return None
        up = self.state.nodes[n]["better"] == "up"
        if mi(lm) >= mi(t["by"]):
            v = self.node(n, str(t["by"]))
            if v is None:
                return None
            g = v - t["value"] if up else t["value"] - v
            return {"after": True, "status": "met" if g >= 0 else "missed", "gap": g, "pace": t["value"], "latest": v, "month": str(t["by"])}
        pv = start + (t["value"] - start) * (mi(lm) - mi(t["from"])) / (mi(t["by"]) - mi(t["from"]))
        v = self.node(n, lm)
        g = v - pv if up else pv - v
        return {"after": False, "status": "on" if g >= 0 else "behind", "gap": g, "pace": pv, "latest": v, "month": lm}

    def quarterly(self, n: int) -> bool:
        m = self.state.nodes.get(n, {}).get("metric")
        return bool(m) and self.defs.get(m, {}).get("config", {}).get("meta", {}).get("grain") == "quarter"

    def moves(self, n: int) -> dict | None:
        """Node n's unusual moves at this cut, or None when it isn't measured. A quarterly node has too little history."""
        m = self.state.nodes.get(n, {}).get("metric")
        if not m:
            return None
        if self.quarterly(n):
            return {"too_little": True, "list": []}
        series = self.series.get(self.twins.get(n, m), {})
        return {"too_little": False, "list": [{**x, "node": n} for x in marks(series, MONTH_ONE, self.cut(m))]}

    def reconcile(self, p: int) -> dict | None:
        """Node p's formula against its metric: the months it can be checked, the first month it's off by more than the
        tolerance (None when it reconciles), and the gap, formula minus metric, each month from then."""
        x = self.state.nodes.get(p, {})
        if not x.get("formula") or not x.get("metric"):
            return None
        tree = F.parse(x["formula"])
        gaps = []
        for m in sorted(k for k, v in self.series.get(x["metric"], {}).items() if v is not None and k <= self.through):
            f = F.evaluate(tree, m, self.node, self.metric)
            if f is not None:
                gaps.append((m, f - self.metric(x["metric"], m)))
        if not gaps:
            return None
        off = next((m for m, g in gaps if abs(g) > TOLERANCE), None)
        return {"from": gaps[0][0], "to": gaps[-1][0], "off": off, "gaps": {m: g for m, g in gaps if off and m >= off}}

    def chain(self) -> dict | None:
        """The constraint chain: from the goal, through formulas, the child whose shortfall costs its parent most."""
        S, L, goal = self.state, self.through, self.state.goal()
        if goal is None:
            return None
        nodes, costs, cur = [goal], [], goal
        while S.nodes[cur].get("formula"):
            kids = [t for t in F.terms(S.nodes[cur]["formula"]) if t in S.targets and self.pace(t)]
            if not kids:
                break
            tree = F.parse(S.nodes[cur]["formula"])
            base = F.evaluate(tree, L, self.node, self.metric)
            if base is None:
                break
            up = S.nodes[cur]["better"] == "up"
            cost = {}
            for t in kids:
                alt = F.evaluate(tree, L, self.node, self.metric, {t: self.pace(t)["pace"]})
                if alt is not None:
                    cost[t] = alt - base if up else base - alt
            if not cost:
                break
            best = max(cost, key=cost.get)
            costs.append(cost)
            nodes.append(best)
            cur = best
        if len(nodes) < 2:
            return None
        return {"nodes": nodes, "costs": costs}

    def on_chain(self) -> tuple[set[int], set[str]]:
        """Chain nodes, and the drivers that feed a chain node directly or through other drivers."""
        ch = self.chain()
        if not ch:
            return set(), set()
        reach, drivers, grew = set(ch["nodes"]), set(), True
        while grew:
            grew = False
            for k, d in self.state.drivers.items():
                if k not in drivers and d["to"] in reach:
                    drivers.add(k)
                    reach.add(d["from"])
                    grew = True
        return set(ch["nodes"]), drivers


def open_rank(state: State, x: str) -> float:
    r = math.inf
    for q in state.log.questions:
        a = state.answers.get(q["id"])
        if a and a.get("state") == "answered":
            continue
        if x in [str(v) for v in q.get("about") or []] and q["id"] in state.ranks:
            r = min(r, state.ranks[q["id"]])
    return r


def open_moves(values: Values, pending: set | None = None) -> list[dict]:
    """Unusual moves with no research describing them, accepted or pending: (node, month) pairs in pending."""
    S, pending = values.state, pending or set()
    described = {(S.research(r)["describes"]["node"], str(S.research(r)["describes"]["month"]))
                 for r in S.current() if S.research(r).get("describes")}
    out = []
    for n in S.order:
        for mv in (values.moves(n) or {}).get("list", []):
            if (n, mv["month"]) not in described | pending:
                out.append(mv)
    return out


def queue(values: Values, pending: set | None = None) -> list[dict]:
    """The agent's queue, in the views' queueAt order. Drivers sort on the chain first, then by the rank leadership gave
    the open questions about them, then by how weak their evidence is; ties in the order the tree added the node they
    feed. Two rules come first: an unexplained move on the chain goes ahead of everything, and a move off the chain goes
    just ahead of the first driver that uses its node, or last when none does."""
    S = values.state
    chain_nodes, chain_drivers = values.on_chain()
    testable = [d for d, x in S.drivers.items() if S.measured(x["from"]) and S.measured(x["to"])]
    pos = {d: i for i, d in enumerate(S.drivers)}

    def key(d):
        return (0 if d in chain_drivers else 1, open_rank(S, d), S.level(d)["rung"], S.order.index(S.drivers[d]["to"]), pos[d])

    items = [{"kind": "driver", "id": d, "chain": d in chain_drivers} for d in sorted(testable, key=key)]
    moves = open_moves(values, pending)

    def item(mv, chain):
        return {"kind": "move", "id": f"move {mv['node']}", "node": mv["node"], "move": mv, "chain": chain}

    for mv in reversed([m for m in moves if m["node"] in chain_nodes]):
        items.insert(0, item(mv, True))
    for mv in [m for m in moves if m["node"] not in chain_nodes]:
        at = next((i for i, x in enumerate(items) if x["kind"] == "driver" and mv["node"] in (S.drivers[x["id"]]["from"], S.drivers[x["id"]]["to"])), None)
        items.append(item(mv, False)) if at is None else items.insert(at, item(mv, False))
    return items
