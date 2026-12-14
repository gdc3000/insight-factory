"""Loop steps 4 and 5 for one run: test each driver in the queue and propose what the evidence supports.

A TestRun holds what one run writes across its queue items: analyses, research, initiatives, and proposals. Each
queue item is its own agent session with the tools in item_tools(); agent.py starts them in the queue's order. Code,
not the agent, sets each piece of research's method (from the analysis it rests on), what it held fixed, its
author and date, and every id. A record reaches the run's folder only when the agent submits it in a proposal.
"""

import json
import pathlib

import yaml

import analysis as A
import tree as T
from session import Session, ToolError, fmt, metric_measures

DIMENSIONS = {"segment": "account__segment", "region": "account__region", "acquisition_channel": "account__acquisition_channel",
              "onboarding_flow": "account__onboarding_flow", "signup_month": "account__created_at__month"}
EXPECTED = {"+": 1, "-": -1}


class TestRun:
    def __init__(self, session: Session):
        self.s = session
        self.state = session.state
        self.next = {k: session.log.next_id(k) for k in ("P", "R", "I")}
        self.next_a = 1
        self.analyses: dict[str, dict] = {}
        self.research: dict[str, dict] = {}  # submitted research, by id
        self.inits: dict[str, dict] = {}  # submitted initiatives, by id
        self.proposals: list[dict] = []
        session.values = session._query(session.metrics) if session.metrics else {}
        self.values = T.Values(self.state, session.values, session.through)
        self.item: str | None = None
        self.drafts: dict[str, dict] = {}  # this item's unsubmitted records: R or I id -> record
        self.item_analyses: list[str] = []

    # ---------- Items ----------
    def queue(self) -> list[dict]:
        return T.queue(self.values)

    def start(self, driver: str) -> None:
        self.item, self.drafts, self.item_analyses = driver, {}, []

    def finish(self) -> dict:
        """Close the item. Records the agent didn't submit are dropped."""
        dropped = sorted(self.drafts)
        for rid in dropped:
            self.s.log.research.pop(rid, None)
        self.item, self.drafts = None, {}
        return {"dropped": dropped}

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

    def read_tree(self) -> str:
        S = self.state
        ch = self.values.chain()
        lines = [f"Company date {self.s.date}; data through {self.s.through}.", "", "Nodes:"]
        lines += [f"- {self.node_line(n)}" for n in S.order]
        lines += ["", "Drivers, with their level on the approved tree:"]
        for k, d in S.drivers.items():
            lines.append(f"- {k} ({d['sign']}) {S.level(k)['key']}: {d['statement']}")
        if ch:
            lines += ["", "Constraint chain: " + " → ".join(f"{n} {S.nodes[n]['name']}" for n in ch["nodes"])]
        lines += ["", "Queue: " + ", ".join(q["id"] for q in self.queue())]
        done = [f"- {r['id']} tests {t['driver']}, {t['direction']} ({r['method']}): {t['finding']}"
                for r in self.research.values() for t in r.get("tests") or []]
        lines += ["", "Research this run has proposed so far:"] + (done or ["- none"])
        lines += ["", "Account attributes for within: " + ", ".join(DIMENSIONS) + ", or account for each account's own average."]
        return "\n".join(lines)

    # ---------- Analyses ----------
    def run_analysis(self, a: dict) -> str:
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
        except ValueError as e:
            raise ToolError(str(e))
        aid = f"A{self.next_a}"
        self.next_a += 1
        text = A.describe(spec, res)
        self.analyses[aid] = {"id": aid, "item": self.item, "spec": spec, "result": res, "text": text,
                              "query": {"metrics": {n: grains[n] for n in names}, "group_by": ["account"],
                                        "dimensions": [DIMENSIONS[within]] if within in DIMENSIONS else []},
                              "definitions": self.definitions(names)}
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
            tp = out[n].get("type_params") or {}
            todo += [r if isinstance(r, str) else r.get("name") for r in [tp.get("numerator"), tp.get("denominator"), tp.get("metric")]
                     + list(tp.get("metrics") or []) if r]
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
        aid = a.get("analysis")
        if aid not in self.item_analyses:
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
        rec = {"id": rid, "method": res["method"], "how": a["how"].strip(),
               "author": {"agent": True, "run": self.s.run["run"]}, "date": self.s.date,
               "sample": f"{res['accounts']:,} accounts, {res['periods']} ({res['rows']:,} account-{res['grain']}s)",
               "held": held, "tests": [test], "analyses": [aid] + [x for x in self.item_analyses if x != aid],
               "link": f"research/{rid}/analyses.json"}
        if str(a.get("caveat") or "").strip():
            rec["caveat"] = a["caveat"].strip()
        self.drafts[rid] = rec
        self.s.log.research[rid] = rec  # so deciders can read it; it reaches disk only when submitted
        rung = T.METHOD_RUNG[rec["method"]]
        cause = f" Common cause: {test['common_cause']}." if "common_cause" in test else " No common cause named."
        return (f"Wrote {rid}: {direction} {d}, {rec['method']}, so it sits on the {T.LEVELS[rung]} rung. Held fixed: "
                f"{held or 'nothing'}.{cause} Submit it with submit_proposals.")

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
            if not str(a["due"])[:7].replace("-", "").isdigit() or len(str(a["due"])) != 7:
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

    def submit(self, proposals: list[dict]) -> str:
        if not self.drafts:
            raise ToolError("Nothing to submit: write research or propose an initiative first.")
        seen, problems, built = set(), [], []
        for i, p in enumerate(proposals or [], 1):
            if not str(p.get("title", "")).strip() or not str(p.get("summary", "")).strip():
                problems.append(f"Proposal {i} needs a title and a summary.")
            changes = []
            for it in p.get("items") or []:
                key = str(it).split()[-1]
                if key not in self.drafts:
                    problems.append(f"Proposal {i}: {it!r} isn't something you wrote this session ({sorted(self.drafts)}).")
                elif key in seen:
                    problems.append(f"Proposal {i}: {key} is in an earlier proposal.")
                else:
                    seen.add(key)
                    changes.append({"add_initiative": self.drafts[key]} if key.startswith("I") else {"accept_research": {"research": key}})
            changes.sort(key=lambda c: 0 if "add_initiative" in c else 1)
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
            (self.research if key.startswith("R") else self.inits)[key] = rec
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


def item_tools(t: TestRun) -> list[tuple]:
    """(name, description, schema, function, blocking) for one queue item's session."""
    s = t.s
    obj = {"type": "object", "properties": {}}
    return [
        ("read_memo", "Read the company's strategy memo.", obj, lambda a: s.read_memo(), False),
        ("read_tree", "Read the approved tree: nodes with their metrics, targets, and pace; drivers with their level; the "
                      "constraint chain; the queue; and the research this run has proposed so far.", obj, lambda a: t.read_tree(), True),
        ("read_metric_layer", "Read the data team's semantic models: the measures and dimensions metrics are built from.", obj,
         lambda a: s.read_metric_layer(), False),
        ("define_metrics", "Define or replace MetricFlow metrics for your analyses, such as an account's size. Checks them with "
                           "MetricFlow and returns each one's values. They aren't proposed.",
         {"type": "object", "properties": {"yaml": {"type": "string", "description": "A YAML document whose one key, metrics, lists the definitions."}},
          "required": ["yaml"]}, lambda a: s.define_metrics(a["yaml"]), True),
        ("run_analysis", "Run one analysis on a panel with one row per account and period, built from metrics grouped by "
                         "account. A quarterly variable makes the panel quarterly, and monthly ones are averaged over the quarter.",
         {"type": "object", "properties": {
             "method": {"type": "string", "enum": ["correlation", "partial_correlation", "regression"]},
             "outcome": {"type": "string", "description": "A metric name: the driver's effect."},
             "predictor": {"type": "string", "description": "A metric name: the driver's cause."},
             "controls": {"type": "array", "items": {"type": "string"}, "description": "Metric names to hold fixed."},
             "within": {"type": "string", "description": "none (default); account, to compare each account with its own average; "
                                                         "or an account attribute: " + ", ".join(DIMENSIONS) + "."},
             "lag": {"type": "integer", "minimum": 0, "maximum": 2, "description": "Take the predictor and controls this many periods earlier."},
             "account_level": {"type": "array", "items": {"type": "string"},
                               "description": "Predictor or controls to use as one value per account, the mean over its periods, "
                                              "such as a rate measured once at signup."}},
          "required": ["method", "outcome", "predictor"]}, t.run_analysis, True),
        ("write_research", "Record the research one analysis supports, for the driver you're testing. Code sets its method, rung, "
                           "and what it held fixed from the analysis.",
         {"type": "object", "properties": {
             "analysis": {"type": "string", "description": "The analysis id the verdict rests on, such as A3."},
             "direction": {"type": "string", "enum": ["for", "against", "inconclusive"]},
             "effect": {"type": "string", "description": "The effect size with its 95% interval, in plain units."},
             "finding": {"type": "string", "description": "One plain sentence an executive can read."},
             "how": {"type": "string", "description": "One sentence on what was computed."},
             "caveat": {"type": "string", "description": "What a reader needs to weigh the result."},
             "common_cause": {"type": "string", "description": "Something the analysis held fixed that drives both ends of the driver, "
                                                               "as a node number or the plain name code lists. Leave out if none."}},
          "required": ["analysis", "direction", "effect", "finding", "how"]}, t.write_research, False),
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
        ("submit_proposals", "Submit everything you wrote this session as proposals, each for one decider.",
         {"type": "object", "properties": {"proposals": {"type": "array", "items": {
             "type": "object", "properties": {
                 "title": {"type": "string"}, "summary": {"type": "string"},
                 "items": {"type": "array", "items": {"type": "string"}, "description": "Such as research R3 or initiative I2."}},
             "required": ["title", "summary", "items"]}}},
          "required": ["proposals"]}, lambda a: t.submit(a["proposals"]), False),
    ]
