"""Loop steps 4 and 5 for one run: work each item in the queue and propose what the evidence supports.

A TestRun holds what one run writes across its queue items: analyses, research, initiatives, metric changes, and
proposals. Each queue item is its own agent session with the tools in item_tools(): a driver to test, or an unusual
move to explain. agent.py starts them in the queue's order. Code, not the agent, sets each piece of research's method
(from the analysis it rests on), what it held fixed, the research it replaces, the questions it was done for, its
author and date, and every id. A record reaches the run's folder only when the agent submits it in a proposal.
"""

import json
import pathlib
import re

import yaml

import analysis as A
import formula as F
import tree as T
from session import Session, ToolError, fmt, metric_deps, metric_measures, quarter_end

DIMENSIONS = {"segment": "account__segment", "region": "account__region", "acquisition_channel": "account__acquisition_channel",
              "onboarding_flow": "account__onboarding_flow", "signup_month": "account__created_at__month"}
EXPECTED = {"+": 1, "-": -1}
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
EXPLANATIONS = ("data", "business", "unexplained")
ORDER = {"add_initiative": 0, "change_node": 1, "accept_research": 2, "answer_question": 3}


def plain(v: float, format_: str, signed: bool = False) -> str:
    """A value in words a reader takes in at once: $0.231M, 29.3 pts, or a count."""
    sign = "+" if signed and v >= 0 else "-" if v < 0 else ""
    a = abs(v)
    if format_ == "usd":
        return f"{sign}${a:.3f}M"
    if format_ == "pct":
        return f"{sign}{a:.2f} pts"
    return sign + fmt(a, format_)


def month_name(ym: str) -> str:
    y, m = ym.split("-")
    return ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
            "December"][int(m) - 1] + " " + y


class TestRun:
    def __init__(self, session: Session):
        self.s = session
        self.state = session.state
        self.next = {k: session.log.next_id(k) for k in ("P", "R", "I")}
        self.next_a = 1
        self.analyses: dict[str, dict] = {}
        self.research: dict[str, dict] = {}  # submitted research, by id
        self.inits: dict[str, dict] = {}  # submitted initiatives, by id
        self.changes: dict[str, dict] = {}  # submitted metric changes, by "node N"
        self.proposals: list[dict] = []
        self.values = session.node_values() if session.approved else T.Values(self.state, {}, session.through)
        session.values = self.values.series
        self.state.reconciles = self.reconciles
        self.item: str | None = None
        self.kind: str | None = None  # driver or move
        self.mv: dict | None = None  # the move this item explains
        self.drafts: dict[str, dict] = {}  # this item's unsubmitted records: R or I id, or "node N" -> record
        self.item_analyses: list[str] = []

    # ---------- Items ----------
    def queue(self) -> list[dict]:
        return T.queue(self.values)

    def start(self, q: dict) -> None:
        self.item, self.kind, self.mv = q["id"], q["kind"], q.get("move")
        self.drafts, self.item_analyses = {}, []
        if self.kind == "driver":  # the metrics the current research used, so a rerun can use them by name
            for r in self.current_research(q["id"]):
                for an in self.analyses_of(r)[:1]:
                    for name, d in (an.get("definitions") or {}).items():
                        self.s.metrics.setdefault(name, d)

    def finish(self) -> dict:
        """Close the item. Records the agent didn't submit are dropped."""
        dropped = sorted(self.drafts)
        for rid in dropped:
            self.s.log.research.pop(rid, None)
        self.item, self.kind, self.mv, self.drafts = None, None, None, {}
        return {"dropped": dropped}

    # ---------- The tree's records ----------
    def current_research(self, d: str) -> list[str]:
        return [r for r in self.state.current() if any(t["driver"] == d for t in self.state.research(r).get("tests") or [])]

    def analyses_of(self, rid: str) -> list[dict]:
        """The analyses a research record rests on, its verdict's first."""
        f = self.s.log.dir / "research" / rid / "analyses.json"
        return json.loads(f.read_text()) if f.exists() else []

    def answered(self, q: dict) -> bool:
        return (self.state.answers.get(q["id"]) or {}).get("state") == "answered"

    def open_questions(self, about=None) -> list[dict]:
        return [q for q in self.s.log.questions if not self.answered(q)
                and (about is None or str(about) in [str(v) for v in q.get("about") or []])]

    def move_question(self, n: int) -> dict | None:
        return next((q for q in self.open_questions(n) if q.get("move")), None)

    def open_initiatives(self, d: str) -> dict[str, dict]:
        """Research initiatives not yet delivered that answer driver d, directly or through a question about it."""
        about_d = {q["id"] for q in self.s.log.questions if d in [str(v) for v in q.get("about") or []]}
        done = T.delivered(self.state)
        return {i: x for i, x in self.state.inits.items() if x.get("kind") == "research" and i not in done
                and set(x.get("answers") or []) & ({d} | about_d)}

    def replaces(self, d: str, rung: int) -> str | None:
        """The agent's current research on driver d at the same rung from an earlier run: a rerun replaces it."""
        prior = [r for r in self.current_research(d) if (self.state.research(r).get("author") or {}).get("agent")
                 and (self.state.research(r)["author"].get("run") or 0) < self.s.run["run"]
                 and T.METHOD_RUNG[self.state.research(r)["method"]] == rung]
        return prior[-1] if prior else None

    def reconciles(self, after: T.State, n: int) -> bool:
        V = T.Values(after, self.s.values, self.s.through)
        return all(not (V.reconcile(p) or {}).get("off") for p in T.formulas_with(after, n))

    # ---------- Prompts ----------
    def driver_context(self, d: str) -> str:
        """The driver's current research, with what it held fixed, the common cause it named, and the analysis it rests on,
        and the research planned for it."""
        lines = []
        for r in self.current_research(d):
            rec = self.state.research(r)
            t = next(t for t in rec["tests"] if t["driver"] == d)
            who = f"run {rec['author']['run']}" if (rec.get("author") or {}).get("agent") else (rec.get("author") or {}).get("team", "a person")
            line = f"- {r} ({who}, {rec['method']}, {t['direction']}): {t['finding']} Effect: {t['effect'].rstrip('.')}."
            name = lambda v: f"node {v}" if isinstance(v, int) else str(v)  # noqa: E731
            if rec.get("held"):
                line += f" Held fixed: {', '.join(name(v) for v in rec['held'])}."
            if t.get("common_cause") is not None:
                line += f" Common cause: {name(t['common_cause'])}."
            an = self.analyses_of(r)[:1]
            if an:
                spec = {k: v for k, v in an[0]["spec"].items() if v not in ([], "none", 0) or k in ("method", "outcome", "predictor")}
                line += f" Its analysis: {json.dumps(spec, ensure_ascii=False)}."
                extra = sorted(n for n in an[0].get("definitions") or {} if n not in self.s.approved)
                if extra:
                    line += f" Metrics it defined, available in this session: {', '.join(extra)}."
            lines.append(line)
        out = ("Current research on this driver:\n" + "\n".join(lines) + "\nResearch you write replaces the current research on the "
               "same rung.") if lines else "This driver has no research yet."
        inits = self.open_initiatives(d)
        if inits:
            out += "\n\nResearch planned for it:\n" + "\n".join(
                f"- {i}, {x['name']} ({x['owner']}{', due ' + str(x['due']) if x.get('due') else ''}): {x['aim']}" for i, x in inits.items())
        return out

    def move_context(self) -> str:
        mv, S = self.mv, self.state
        n = mv["node"]
        x = S.nodes[n]
        meta = self.s.metrics[x["metric"]]["config"]["meta"]
        window = self.values.twins.get(n, x["metric"]) != x["metric"]
        what = "jump" if mv["up"] else "drop"
        q = self.move_question(n)
        return (f"Explain an unusual {what} in node {n} ({x['name']}) in {month_name(mv['month'])}. "
                f"{'Its monthly measure' if window else 'It'} changed by {plain(mv['change'], meta['format'], True)} that month, "
                f"against a median change of {plain(mv['median'], meta['format'], True)} and a usual spread of "
                f"{plain(mv['spread'], meta['format'])} in earlier months. Its metric is {x['metric']}"
                + (", a trailing sum, so code checks the monthly measure it sums." if window else ".")
                + (f" The data raised {q['id']}: \"{q['text']}\"" if q else ""))

    # ---------- Reading ----------
    def node_line(self, n: int) -> str:
        S, x = self.state, self.state.nodes[n]
        if x.get("metric"):
            meta = self.s.metrics[x["metric"]]["config"]["meta"]
            lm = self.values.last_month(n)
            what = f"metric {x['metric']} ({meta['grain']}, {meta['format']})" + (
                f", latest {fmt(self.values.node(n, lm), meta['format'])} in {lm}" if lm else "")
        else:
            what = f"not measured; needs {str(x.get('needs')).rstrip('.')}"
        line = f"{n} {x['name']}{' (goal)' if x.get('goal') else ''}: {x['definition']} Owner {x['owner']}; better {x['better']}; {what}."
        if x.get("formula"):
            line += f" Formula: {x['formula']}."
        t = S.targets.get(n)
        if t:
            p = self.values.pace(n)
            line += f" Target {t['value']} by {t['by']}, from {t['from']}" + (
                f": {p['status']} pace by {abs(p['gap']):.3g}" if p and not p["after"] else f": {p['status']}" if p else "") + "."
        return line

    def formula_line(self, p: int) -> str:
        r = self.values.reconcile(p)
        if not r:
            return f"- Node {p}'s formula can't be checked against its metric yet."
        if not r["off"]:
            return f"- Node {p}'s formula reconciles with its metric every month from {r['from']} to {r['to']}."
        gaps = ", ".join(f"{m} {g:+.3f}" for m, g in r["gaps"].items())
        since = (f"reconciles from {r['from']} through {F.shift(r['off'], -1)}, then is off" if r["off"] > r["from"] else "is off from the start")
        return f"- Node {p}'s formula {since} (formula minus metric, in node {p}'s units): {gaps}."

    def move_lines(self) -> list[str]:
        S, out = self.state, []
        pending = {(r["describes"]["node"], str(r["describes"]["month"])): rid for rid, r in self.research.items() if r.get("describes")}
        accepted = {(S.research(r)["describes"]["node"], str(S.research(r)["describes"]["month"])): r
                    for r in S.current() if S.research(r).get("describes")}
        for n in S.order:
            mv = self.values.moves(n)
            if mv is None:
                continue
            if mv["too_little"]:
                out.append(f"- {n} {S.nodes[n]['name']}: too little history to flag.")
                continue
            fmt_ = self.s.metrics[S.nodes[n]["metric"]]["config"]["meta"]["format"]
            for m in mv["list"]:
                key = (n, m["month"])
                state = (f"explained by {accepted[key]} ({S.research(accepted[key])['describes']['explanation']})" if key in accepted
                         else f"explanation proposed in {pending[key]}" if key in pending else "unexplained")
                out.append(f"- {n} {S.nodes[n]['name']}: unusual {'jump' if m['up'] else 'drop'} in {m['month']}, a change of "
                           f"{plain(m['change'], fmt_, True)} against a median of {plain(m['median'], fmt_, True)} and a spread of "
                           f"{plain(m['spread'], fmt_)}; {state}.")
        return out or ["- none"]

    def read_tree(self) -> str:
        S = self.state
        ch = self.values.chain()
        lines = [f"Company date {self.s.date}; data through {self.s.through}.", "", "Nodes:"]
        lines += [f"- {self.node_line(n)}" for n in S.order]
        forms = [self.formula_line(p) for p in S.order if S.nodes[p].get("formula")]
        if forms:
            lines += ["", "Formulas against their metrics:"] + forms
        lines += ["", "Unusual moves, which code marks when a month's change sits more than three times the usual spread from the "
                      "median of earlier changes (a node over a trailing window is checked on the monthly measure it sums):"]
        lines += self.move_lines()
        lines += ["", "Drivers, with their level on the approved tree:"]
        for k, d in S.drivers.items():
            lines.append(f"- {k} ({d['sign']}) {S.level(k)['key']}: {d['statement']}")
        if ch:
            lines += ["", "Constraint chain: " + " → ".join(f"{n} {S.nodes[n]['name']}" for n in ch["nodes"])]
        qs = self.open_questions()
        lines += ["", "Open questions:"] + ([f"- {q['id']} (asked by {q['asked_by']}, {q['date']}): {q['text']} About: "
                                            f"{', '.join(str(v) for v in q.get('about') or [])}." for q in qs] or ["- none"])
        lines += ["", "Queue: " + ", ".join(q["id"] for q in self.queue())]
        done = [f"- {r['id']} tests {t['driver']}, {t['direction']} ({r['method']}): {t['finding']}"
                for r in self.research.values() for t in r.get("tests") or []]
        done += [f"- {r['id']} describes node {r['describes']['node']} from {r['describes']['month']}, {r['describes']['explanation']}: "
                 f"{r['describes']['finding']}" for r in self.research.values() if r.get("describes")]
        lines += ["", "Research this run has proposed so far:"] + (done or ["- none"])
        lines += ["", "Account attributes for within: " + ", ".join(DIMENSIONS) + ", or account for each account's own average."]
        return "\n".join(lines)

    # ---------- Metrics ----------
    def define(self, text: str) -> str:
        out = self.s.define_metrics(text)
        if self.kind == "move":  # a description's record holds the queries it rests on
            aid = f"A{self.next_a}"
            self.next_a += 1
            self.analyses[aid] = {"id": aid, "item": self.item, "kind": "metrics", "yaml": text, "output": out}
            self.item_analyses.append(aid)
        return out

    # ---------- Analyses ----------
    def run_analysis(self, a: dict) -> str:
        if a.get("method") == "experiment":
            return self.run_experiment(a)
        names = [a.get("outcome"), a.get("predictor"), *(a.get("controls") or [])]
        unknown = [n for n in names if n not in self.s.metrics]
        if unknown:
            raise ToolError(f"No metric named {unknown}. Use a node's metric or one you defined: {sorted(self.s.metrics)}.")
        if len(set(names)) != len(names):
            raise ToolError("outcome, predictor, and controls must be different metrics.")
        within = a.get("within") or "none"
        if within not in ("none", "account", *DIMENSIONS):
            raise ToolError(f"within is none, account, or one of {list(DIMENSIONS)}.")
        extra = set(a.get("account_level") or []) - set(names[1:])
        if extra:
            raise ToolError(f"account_level names the predictor or controls only, not {sorted(extra)}.")
        spec = {k: a[k] for k in ("method", "outcome", "predictor") if k in a}
        spec.update({"controls": list(a.get("controls") or []), "within": within, "lag": int(a.get("lag") or 0),
                     "account_level": list(a.get("account_level") or [])})
        data = self.s.by_account(names)
        grains = {n: self.s.metrics[n]["config"]["meta"]["grain"] for n in names}
        dims = self.s.account_dimensions(DIMENSIONS) if within in DIMENSIONS else {}
        try:
            cols, info = A.assemble(spec, data, grains, dims)
            res = A.run(spec, cols, info)
            slope = A.same_period_slope(spec, cols)
            if slope is not None:
                res["same_period_slope"] = slope
        except ValueError as e:
            raise ToolError(str(e))
        return self.record(spec, res, A.describe(spec, res), {n: grains[n] for n in names},
                           [DIMENSIONS[within]] if within in DIMENSIONS else [])

    def run_experiment(self, a: dict) -> str:
        names = [a.get("outcome"), a.get("predictor")]
        unknown = [n for n in names if n not in self.s.metrics]
        if unknown:
            raise ToolError(f"No metric named {unknown}. Use a node's metric or one you defined: {sorted(self.s.metrics)}.")
        if names[0] == names[1]:
            raise ToolError("outcome and predictor must be different metrics.")
        exps = self.s.assignments()
        listed = "; ".join(f"{e} ({len(x):,} accounts assigned {min(m for _, m in x.values())} to {max(m for _, m in x.values())}, "
                           f"variants {', '.join(sorted({v for v, _ in x.values()}))})" for e, x in sorted(exps.items())) or "none"
        name, treat = a.get("experiment"), a.get("treatment")
        if name not in exps:
            raise ToolError(f"No experiment named {name!r} in the data. Experiments: {listed}.")
        if treat not in {v for v, _ in exps[name].values()}:
            raise ToolError(f"treatment names one of {name}'s variants: {listed}.")
        k = int(a.get("months_after") if a.get("months_after") is not None else 2)
        if not 1 <= k <= 12:
            raise ToolError("months_after is 1 to 12.")
        data = self.s.by_account(names)
        grains = {n: self.s.metrics[n]["config"]["meta"]["grain"] for n in names}
        y_name, x_name = names
        pred: dict = {}
        for (acct, p), v in data[x_name].items():
            if v is not None:
                pred.setdefault(acct, {})[p] = v
        rows, lost, soon, first = [], {treat: 0, "other": 0}, 0, None
        for acct, (variant, ym) in exps[name].items():
            at = F.shift(ym, k)
            if grains[y_name] == "quarter":
                at = quarter_end(at)
            if at > self.s.through:
                soon += 1
                first = min(first or at, at)
                continue
            yv = data[y_name].get((acct, at))
            xs = [v for p, v in (pred.get(acct) or {}).items() if ym <= p <= at]
            if yv is None or not xs:
                lost[treat if variant == treat else "other"] += 1
                continue
            rows.append((variant == treat, sum(xs) / len(xs), yv))
        if not rows and soon:
            raise ToolError(f"No assigned account has {y_name} {k} month(s) after assignment by {self.s.through}; the first can be "
                            f"read in {first}.")
        assigned = sorted(m for _, m in exps[name].values())
        spec = {"method": "experiment", "experiment": name, "treatment": treat, "outcome": y_name, "predictor": x_name,
                "months_after": k, "controls": [], "within": "none", "lag": 0, "account_level": []}
        try:
            res = A.experiment(rows, spec, {"periods": f"{assigned[0]} to {assigned[-1]}", "dropped": lost})
        except ValueError as e:
            raise ToolError(str(e))
        text = A.describe_experiment(spec, res) + (f" {soon:,} assigned accounts don't reach their outcome month by "
                                                   f"{self.s.through} and aren't in the readout." if soon else "")
        return self.record(spec, res, text, {n: grains[n] for n in names}, [], experiment=name)

    def record(self, spec: dict, res: dict, text: str, grains: dict, dims: list, experiment: str | None = None) -> str:
        aid = f"A{self.next_a}"
        self.next_a += 1
        query = {"metrics": grains, "group_by": ["account"], "dimensions": dims}
        if experiment:
            query["experiment"] = experiment
        self.analyses[aid] = {"id": aid, "item": self.item, "spec": spec, "result": res, "text": text, "query": query,
                              "definitions": self.definitions(list(grains))}
        self.item_analyses.append(aid)
        return f"{aid}: {text}"

    def definitions(self, names: list[str]) -> dict:
        """The definitions an analysis used, with every metric they build on, so it can be rerun from its record."""
        out, todo = {}, list(names)
        while todo:
            n = todo.pop()
            if n in out or n not in self.s.metrics:
                continue
            out[n] = self.s.metrics[n]
            todo += metric_deps(out[n])
        return dict(sorted(out.items()))

    def held(self, spec: dict) -> list:
        """What an analysis held fixed: node numbers for node metrics, plain names otherwise."""
        out = []
        for c in spec["controls"]:
            ms = frozenset(metric_measures(c, self.s.metrics))
            node = next((n for n, x in self.state.nodes.items() if x.get("metric")
                         and frozenset(metric_measures(x["metric"], self.s.metrics)) == ms), None)
            out.append(node if node is not None else (self.s.metrics[c].get("label") or c))
        if spec["within"] == "account":
            out.append("account")
        elif spec["within"] != "none":
            out.append(spec["within"].replace("_", " "))
        return out

    def same_quantity(self, metric: str, n: int) -> bool:
        node = self.state.nodes[n].get("metric")
        return bool(node) and frozenset(metric_measures(metric, self.s.metrics)) == frozenset(metric_measures(node, self.s.metrics))

    # ---------- Research ----------
    def write_research(self, a: dict) -> str:
        if self.kind != "driver":
            raise ToolError("This session explains an unusual move. Record what you found with write_description.")
        aid = a.get("analysis")
        if aid not in self.item_analyses or "spec" not in self.analyses[aid]:
            raise ToolError(f"{aid} isn't an analysis from this session. Run one with run_analysis first.")
        an, d = self.analyses[aid], self.item
        drv = self.state.drivers[d]
        spec, res = an["spec"], an["result"]
        if not self.same_quantity(spec["predictor"], drv["from"]) or not self.same_quantity(spec["outcome"], drv["to"]):
            raise ToolError(f"Research on {d} needs an analysis of node {drv['to']}'s quantity (outcome) on node {drv['from']}'s "
                            f"(predictor). {aid} has {spec['outcome']} on {spec['predictor']}.")
        direction = a.get("direction")
        lo, hi, sign = res["low"], res["high"], EXPECTED[drv["sign"]]
        excludes = lo > 0 or hi < 0
        side = 1 if lo > 0 else -1 if hi < 0 else 0
        if direction == "for" and side != sign:
            raise ToolError(f"for needs an interval on the expected side of zero; {aid}'s runs {lo:+.4g} to {hi:+.4g}.")
        if direction == "against" and side == sign:
            raise ToolError(f"{aid}'s interval ({lo:+.4g} to {hi:+.4g}) sits on the expected side of zero, so it isn't against.")
        if direction == "inconclusive" and excludes:
            raise ToolError(f"{aid}'s interval ({lo:+.4g} to {hi:+.4g}) excludes zero, so it's for or against, not inconclusive.")
        if direction not in ("for", "against", "inconclusive"):
            raise ToolError("direction is for, against, or inconclusive.")
        for k in ("how", "effect", "finding"):
            if not str(a.get(k) or "").strip():
                raise ToolError(f"Research needs {k}.")
        delivers = str(a.get("delivers") or "").strip()
        if delivers and delivers not in self.open_initiatives(d):
            raise ToolError(f"delivers names a research initiative, not yet delivered, that answers {d}: "
                            f"{sorted(self.open_initiatives(d)) or 'none'}.")
        held = self.held(spec)
        test = {"driver": d, "direction": direction, "effect": a["effect"].strip(), "finding": a["finding"].strip()}
        cc = a.get("common_cause")
        if cc not in (None, ""):
            cc = int(cc) if str(cc).strip().isdigit() else str(cc).strip()
            by_name = {c: h for c, h in zip(spec["controls"], held)}  # a control named by its metric name
            cc = by_name.get(cc, cc)
            if cc not in held:
                raise ToolError(f"A common cause must be something the analysis held fixed: {held}.")
            test["common_cause"] = cc
        rid = f"R{self.next['R']}"
        self.next["R"] += 1
        rung = T.METHOD_RUNG[res["method"]]
        rec = {"id": rid, "method": res["method"], "how": a["how"].strip(),
               "author": {"agent": True, "run": self.s.run["run"]}, "date": self.s.date,
               "sample": res.get("sample") or f"{res['accounts']:,} accounts, {res['periods']} ({res['rows']:,} account-{res['grain']}s)",
               "held": held}
        qs = [q["id"] for q in self.open_questions(d)]
        if qs:
            rec["questions"] = qs
        if delivers:
            rec["delivers"] = delivers
        old = self.replaces(d, rung)
        if old:
            rec["replaces"] = old
        rec.update({"tests": [test], "analyses": [aid] + [x for x in self.item_analyses if x != aid and "spec" in self.analyses[x]],
                    "link": f"research/{rid}/analyses.json"})
        if str(a.get("caveat") or "").strip():
            rec["caveat"] = a["caveat"].strip()
        self.drafts[rid] = rec
        self.s.log.research[rid] = rec  # so deciders can read it; it reaches disk only when submitted
        cause = f" Common cause: {test['common_cause']}." if "common_cause" in test else " No common cause named."
        return (f"Wrote {rid}: {direction} {d}, {rec['method']}, so it sits on the {T.LEVELS[rung]} rung. Held fixed: "
                f"{held or 'nothing'}.{cause}" + (f" It replaces {old}." if old else "") + (f" It delivers {delivers}." if delivers else "")
                + " Submit it with submit_proposals.")

    def write_description(self, a: dict) -> str:
        if self.kind != "move":
            raise ToolError("This session tests a driver. write_description records what explains an unusual move.")
        n, month = self.mv["node"], str(a.get("month") or "").strip()
        if not MONTH.match(month) or month > self.s.through:
            raise ToolError(f"month is the month the move began, YYYY-MM, at or before {self.s.through}.")
        ex = a.get("explanation")
        if ex not in EXPLANATIONS:
            raise ToolError("explanation is data, business, or unexplained.")
        for k in ("how", "finding"):
            if not str(a.get(k) or "").strip():
                raise ToolError(f"A description needs {k}.")
        rid = f"R{self.next['R']}"
        self.next["R"] += 1
        q = self.move_question(n)
        rec = {"id": rid, "method": "Description", "how": a["how"].strip(), "author": {"agent": True, "run": self.s.run["run"]},
               "date": self.s.date, "sample": f"Months {T.MONTH_ONE} to {self.s.through}", "held": []}
        if q:
            rec["questions"] = [q["id"]]
        rec.update({"describes": {"node": n, "month": month, "explanation": ex, "finding": a["finding"].strip()},
                    "analyses": list(self.item_analyses), "link": f"research/{rid}/analyses.json"})
        if str(a.get("caveat") or "").strip():
            rec["caveat"] = a["caveat"].strip()
        self.drafts[rid] = rec
        self.s.log.research[rid] = rec
        answer = (f" Submitting it answers {q['id']} with its finding." if q and ex != "unexplained" else
                  f" {q['id']} stays open, since the move is unexplained." if q else "")
        how = "left unexplained" if ex == "unexplained" else f"with a {ex} explanation"
        return f"Wrote {rid}: node {n}'s move from {month}, {how}. It sits on no rung.{answer} Submit it with submit_proposals."

    def propose_initiative(self, a: dict) -> str:
        kind = a.get("kind")
        if kind not in ("research", "data"):
            raise ToolError("kind is research or data. Business initiatives come from the company, not from you.")
        for k in ("name", "aim", "owner"):
            if not str(a.get(k) or "").strip():
                raise ToolError(f"An initiative needs {k}.")
        iid = f"I{self.next['I']}"
        x = {"initiative": iid, "name": a["name"].strip(), "kind": kind, "aim": a["aim"].strip(), "owner": a["owner"].strip()}
        if a.get("due"):
            if not MONTH.match(str(a["due"])):
                raise ToolError("due is a month, YYYY-MM.")
            x["due"] = str(a["due"])
        if kind == "research":
            ans = [str(v) for v in a.get("answers") or []]
            bad = [v for v in ans if v not in self.state.drivers and v not in {q["id"] for q in self.s.log.questions}]
            if not ans or bad:
                raise ToolError(f"A research initiative names the drivers or questions it answers, from the tree: {bad or 'none given'}.")
            x["answers"] = ans
        else:
            nodes = [int(v) for v in a.get("measures") or a.get("fixes") or []]
            if not nodes or any(n not in self.state.nodes for n in nodes):
                raise ToolError("A data initiative names the nodes it makes measurable (measures) or fixes (fixes).")
            x["measures" if a.get("measures") else "fixes"] = nodes
        self.next["I"] += 1
        self.drafts[iid] = x
        return f"Wrote {iid}, a {kind} initiative. Submit it with submit_proposals."

    def propose_metric_change(self, a: dict) -> str:
        n, metric = a.get("node"), a.get("metric")
        if n not in self.state.nodes:
            raise ToolError(f"There's no node {n} in the tree.")
        if metric not in self.s.metrics:
            raise ToolError(f"No metric named {metric!r}. Define it with define_metrics first.")
        old = self.state.nodes[n].get("metric")
        if metric == old:
            raise ToolError(f"{metric} is node {n}'s metric already.")
        if old:
            was, now = self.s.metrics[old]["config"]["meta"], self.s.metrics[metric]["config"]["meta"]
            if (was["format"], was["grain"]) != (now["format"], now["grain"]):
                raise ToolError(f"A node's metric keeps its format and grain ({was['format']}, {was['grain']}), so its targets still read.")
        key = f"node {n}"
        self.drafts[key] = {"node": n, "metric": metric}
        after = self.state.copy()
        after.apply([{"change_node": self.drafts[key]}])
        V = T.Values(after, self.s.values, self.s.through)
        forms = T.formulas_with(after, n)
        lines = [self.formula_line_on(V, p) for p in forms]
        who = (f"Node {n}'s owner decides." if self.reconciles(after, n)
               else "Leadership decides, since a formula it sits in doesn't reconcile with it.")
        return (f"Wrote a metric change: node {n} to {metric}. " + (" ".join(lines) + " " if lines else "It sits in no formula. ")
                + f"{who} Submit it with submit_proposals as metric {n}.")

    def formula_line_on(self, V: T.Values, p: int) -> str:
        r = V.reconcile(p)
        if not r:
            return f"Node {p}'s formula can't be checked."
        return (f"With it, node {p}'s formula reconciles every month from {r['from']} to {r['to']}." if not r["off"]
                else f"With it, node {p}'s formula is off from {r['off']}, by {', '.join(f'{g:+.3f}' for g in r['gaps'].values())}.")

    def submit(self, proposals: list[dict]) -> str:
        if not self.drafts:
            raise ToolError("Nothing to submit: write research, propose an initiative, or propose a metric change first.")
        seen, problems, built = set(), [], []
        for i, p in enumerate(proposals or [], 1):
            if not str(p.get("title", "")).strip() or not str(p.get("summary", "")).strip():
                problems.append(f"Proposal {i} needs a title and a summary.")
            changes = []
            for it in p.get("items") or []:
                m = re.match(r"^\s*(?:metric(?:\s+change)?|node)\s+(\d+)\s*$", str(it))
                key = f"node {m[1]}" if m else str(it).split()[-1]
                if key not in self.drafts:
                    problems.append(f"Proposal {i}: {it!r} isn't something you wrote this session ({sorted(self.drafts)}).")
                elif key in seen:
                    problems.append(f"Proposal {i}: {key} is in an earlier proposal.")
                else:
                    seen.add(key)
                    rec = self.drafts[key]
                    if key.startswith("node "):
                        changes.append({"change_node": rec})
                    elif key.startswith("I"):
                        changes.append({"add_initiative": rec})
                    else:
                        changes.append({"accept_research": {"research": key}})
                        ds = rec.get("describes")
                        if ds and ds["explanation"] != "unexplained" and rec.get("questions"):
                            changes.append({"answer_question": {"question": rec["questions"][0], "state": "answered",
                                                                "text": ds["finding"], "cites": [key]}})
            changes.sort(key=lambda c: ORDER[next(iter(c))])
            if not changes:
                problems.append(f"Proposal {i} has no items.")
            built.append((p, changes))
        left = sorted(set(self.drafts) - seen)
        if left:
            problems.append(f"Not in any proposal: {left}.")
        if problems:
            raise ToolError("\n".join(problems))
        out = []
        for i, (p, changes) in enumerate(built, 1):
            try:
                who, each = T.proposal_decider(self.state, changes)
            except ValueError as e:
                raise ToolError(f"Proposal {i} {e}. Split it so each proposal has one decider.")
            out.append((p, changes, who))
        msgs = []
        for p, changes, who in out:
            pid = f"P{self.next['P']}"
            self.next["P"] += 1
            self.proposals.append({"id": pid, "origin": f"run {self.s.run['run']}", "title": p["title"].strip(),
                                   "summary": p["summary"].strip(), "proposed": self.s.date, "status": "pending",
                                   "decider": who, "changes": changes})
            msgs.append(f"{pid} ({T.lane(who)}, {who}): {p['title'].strip()}")
        for key, rec in self.drafts.items():
            (self.changes if key.startswith("node ") else self.research if key.startswith("R") else self.inits)[key] = rec
        self.drafts = {}
        return "Submitted " + "; ".join(msgs) + "."

    # ---------- Output ----------
    def write(self, out: pathlib.Path) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "proposals.yaml").write_text(f"# Run {self.s.run['run']}'s test-step proposals, all pending, in the proposal log's schema.\n"
                                            + (T.dump(self.proposals) if self.proposals else "[]\n"))
        (out / "run.yaml").write_text(yaml.safe_dump(self.s.run, sort_keys=False))
        for rid, rec in self.research.items():
            d = out / "research" / rid
            d.mkdir(parents=True, exist_ok=True)
            (d / "research.yaml").write_text(T.dump(rec))
            (d / "analyses.json").write_text(json.dumps([self.analyses[x] for x in rec["analyses"]], indent=1, ensure_ascii=False) + "\n")
        if self.changes:
            names, todo = [], [c["metric"] for c in self.changes.values()]
            while todo:
                m = todo.pop(0)
                if m not in names and m in self.s.metrics:
                    names.append(m)
                    todo += metric_deps(self.s.metrics[m])
            (out / "metrics.yml").write_text(
                f"# The MetricFlow metrics run {self.s.run['run']}'s metric changes use. Approving one writes it to the company's models/metrics/.\n"
                + yaml.safe_dump({"metrics": [self.s.metrics[m] for m in names]}, sort_keys=False, allow_unicode=True, width=110))


def item_tools(t: TestRun) -> list[tuple]:
    """(name, description, schema, function, blocking) for one queue item's session."""
    s = t.s
    obj = {"type": "object", "properties": {}}
    return [
        ("read_memo", "Read the company's strategy memo.", obj, lambda a: s.read_memo(), False),
        ("read_tree", "Read the approved tree: nodes with their metrics, targets, and pace; how each formula reconciles with its "
                      "metric; unusual moves; drivers with their level; the constraint chain; open questions; the queue; and the "
                      "research this run has proposed so far.", obj, lambda a: t.read_tree(), True),
        ("read_metric_layer", "Read the data team's semantic models: the measures and dimensions metrics are built from.", obj,
         lambda a: s.read_metric_layer(), False),
        ("define_metrics", "Define or replace MetricFlow metrics, such as an account's size, or a measure filtered to one value of "
                           "a dimension. Checks them with MetricFlow and returns each one's values by month. They aren't proposed.",
         {"type": "object", "properties": {"yaml": {"type": "string", "description": "A YAML document whose one key, metrics, lists the definitions."}},
          "required": ["yaml"]}, lambda a: t.define(a["yaml"]), True),
        ("run_analysis", "Run one analysis. correlation, partial_correlation, and regression use a panel with one row per account "
                         "and period, built from metrics grouped by account; a quarterly variable makes the panel quarterly, and "
                         "monthly ones are averaged over the quarter. experiment reads a randomized experiment in the data: one row "
                         "per assigned account, with the outcome some months after assignment and the predictor from assignment to then.",
         {"type": "object", "properties": {
             "method": {"type": "string", "enum": ["correlation", "partial_correlation", "regression", "experiment"]},
             "outcome": {"type": "string", "description": "A metric name: the driver's effect."},
             "predictor": {"type": "string", "description": "A metric name: the driver's cause."},
             "controls": {"type": "array", "items": {"type": "string"}, "description": "Metric names to hold fixed. Not for experiment."},
             "within": {"type": "string", "description": "none (default); account, to compare each account with its own average; "
                                                         "or an account attribute: " + ", ".join(DIMENSIONS) + ". Not for experiment."},
             "lag": {"type": "integer", "minimum": 0, "maximum": 2, "description": "Take the predictor and controls this many periods earlier."},
             "account_level": {"type": "array", "items": {"type": "string"},
                               "description": "Predictor or controls to use as one value per account, the mean over its periods, "
                                              "such as a rate measured once at signup."},
             "experiment": {"type": "string", "description": "For experiment: the experiment's name in the data."},
             "treatment": {"type": "string", "description": "For experiment: the variant to compare with the others."},
             "months_after": {"type": "integer", "minimum": 1, "maximum": 12,
                              "description": "For experiment: read the outcome this many months after the assignment month (default 2)."}},
          "required": ["method", "outcome", "predictor"]}, t.run_analysis, True),
        ("write_research", "Record the research one analysis supports, for the driver you're testing. Code sets its method, rung, "
                           "what it held fixed, and the research it replaces from the analysis.",
         {"type": "object", "properties": {
             "analysis": {"type": "string", "description": "The analysis id the verdict rests on, such as A3."},
             "direction": {"type": "string", "enum": ["for", "against", "inconclusive"]},
             "effect": {"type": "string", "description": "The effect size with its 95% interval, in plain units."},
             "finding": {"type": "string", "description": "One plain sentence an executive can read."},
             "how": {"type": "string", "description": "One sentence on what was computed."},
             "caveat": {"type": "string", "description": "What a reader needs to weigh the result."},
             "common_cause": {"type": "string", "description": "Something the analysis held fixed that drives both ends of the driver, "
                                                               "as a node number or the plain name code lists. Leave out if none."},
             "delivers": {"type": "string", "description": "The research initiative from the tree this research delivers, such as I3. "
                                                           "Leave out if none."}},
          "required": ["analysis", "direction", "effect", "finding", "how"]}, t.write_research, False),
        ("write_description", "Record what explains the unusual move you're explaining: research that describes the node.",
         {"type": "object", "properties": {
             "month": {"type": "string", "description": "The month the move began, YYYY-MM."},
             "explanation": {"type": "string", "enum": list(EXPLANATIONS),
                             "description": "data: the data stopped measuring the business the way they did before. business: the "
                                            "business itself changed. unexplained: neither can be shown."},
             "finding": {"type": "string", "description": "One plain sentence an executive can read: what happened and how much."},
             "how": {"type": "string", "description": "One sentence on what was compared."},
             "caveat": {"type": "string", "description": "What a reader needs to weigh the explanation."}},
          "required": ["month", "explanation", "finding", "how"]}, t.write_description, False),
        ("propose_initiative", "Propose a research initiative (a test or study a team would run to answer a driver) or a data "
                               "initiative (data a team would add or fix).",
         {"type": "object", "properties": {
             "kind": {"type": "string", "enum": ["research", "data"]},
             "name": {"type": "string"}, "aim": {"type": "string", "description": "One sentence."},
             "owner": {"type": "string", "description": "The team that would run it."},
             "due": {"type": "string", "description": "YYYY-MM, when its result can be read. Optional."},
             "answers": {"type": "array", "items": {"type": "string"}, "description": "For research: the drivers it answers, such as 9→7."},
             "measures": {"type": "array", "items": {"type": "integer"}, "description": "For data: nodes it makes measurable."},
             "fixes": {"type": "array", "items": {"type": "integer"}, "description": "For data: nodes whose data it fixes."}},
          "required": ["kind", "name", "aim", "owner"]}, t.propose_initiative, False),
        ("propose_metric_change", "Propose a new metric for a node, one you defined with define_metrics that measures it correctly. "
                                  "Reports how each formula the node sits in reconciles with it.",
         {"type": "object", "properties": {"node": {"type": "integer"}, "metric": {"type": "string"}}, "required": ["node", "metric"]},
         t.propose_metric_change, False),
        ("submit_proposals", "Submit everything you wrote this session as proposals, each for one decider.",
         {"type": "object", "properties": {"proposals": {"type": "array", "items": {
             "type": "object", "properties": {
                 "title": {"type": "string"}, "summary": {"type": "string"},
                 "items": {"type": "array", "items": {"type": "string"}, "description": "Such as research R3, initiative I2, or metric 4."}},
             "required": ["title", "summary", "items"]}}},
          "required": ["proposals"]}, lambda a: t.submit(a["proposals"]), False),
    ]
