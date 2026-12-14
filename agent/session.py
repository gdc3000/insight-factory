"""One agent run's tools, without the SDK: the metric layer, the draft tree, and the proposals.

A session is bound to one company and one run. At the start it copies the company's dbt project (models
and semantic models, never target/ or logs/) and that run's warehouse into a fresh scratch folder, adds the
metrics approved so far, and runs every MetricFlow call there. No tool takes a path, so the agent reaches the
memo, the semantic models, its run's data, the approved tree, and nothing else: not the other run's warehouse,
truth/, the generator, or the fixture. A run writes only to its own folder, <root>/run<N>/<phase>/, where <root>
is trees/<company> or a scratch copy for the evals.

Values follow two rules about complete periods. A quarter sits at its last month (Q2 2025 is 2025-06), and a
quarter that ends after the data cut is left out. A conversion metric's month is left out until every account
in it has had the whole window by the data cut, since its last month would otherwise read low.
"""

import calendar
import datetime
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

import formula as F
import tree as T

ROOT = pathlib.Path(__file__).resolve().parent.parent
METRIC_LAYER = ROOT / "generator" / "metric_layer.py"
RUNS = {
    1: {"run": 1, "landed": "2025-07-01", "date": "2025-07-02", "through": "2025-06"},
    2: {"run": 2, "landed": "2026-01-05", "date": "2026-01-06", "through": "2025-12"},
}
FIRST_QUERY = "2023-01-01"  # billing history starts in January 2023
SCALE = {"usd": 1e-6, "pct": 100.0, "number": 1.0}  # MetricFlow's units to display units: $M, percent
GRAINS = ("month", "quarter")
NAME = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
JINJA_OK = re.compile(r"\{\{\s*(Dimension|TimeDimension|Entity|Metric)\(")
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TOLERANCE = T.TOLERANCE
ITEM = re.compile(r"^(node|target|driver)\s+(\S+)$")


class ToolError(Exception):
    """A mistake the agent can fix. Its message goes back to the agent."""


def month_end(ym: str) -> str:
    y, m = map(int, ym.split("-"))
    return f"{ym}-{calendar.monthrange(y, m)[1]:02d}"


def ref_name(v) -> str | None:
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return v.get("name")
    return None


def metric_deps(m: dict) -> list[str]:
    """The metrics a metric is built from."""
    tp = m.get("type_params") or {}
    out = [ref_name(tp.get(k)) for k in ("numerator", "denominator", "metric")]
    out += [ref_name(v) for v in tp.get("metrics") or []]
    return [x for x in out if x]


def metric_measures(name: str, metrics: dict, seen: set | None = None) -> set[str]:
    """The semantic models' measures a metric is built from, through any metrics it uses."""
    seen = seen or set()
    if name in seen or name not in metrics:
        return set()
    seen.add(name)
    m = metrics[name]
    tp = m.get("type_params") or {}
    out = set()
    if ref_name(tp.get("measure")):
        out.add(ref_name(tp["measure"]))
    conv = tp.get("conversion_type_params") or {}
    for k in ("base_measure", "conversion_measure"):
        if ref_name(conv.get(k)):
            out.add(ref_name(conv[k]))
    for d in metric_deps(m):
        out |= metric_measures(d, metrics, seen)
    return out


def fmt(v: float | None, format_: str) -> str:
    if v is None:
        return "n/a"
    if format_ == "usd":
        return f"{v:.3f}"
    if format_ == "pct":
        return f"{v:.2f}"
    return f"{v:,.0f}" if abs(v) >= 1000 else f"{v:.4g}"


def quarter_end(ym: str) -> str:
    """The last month of ym's quarter."""
    y, m = map(int, ym.split("-"))
    return f"{y}-{(m - 1) // 3 * 3 + 3:02d}"


WINDOW = re.compile(r"^\s*(\d+)\s*(day|week|month)s?\s*$")


def complete_through(m: dict, through: str) -> str:
    """The last month a metric's values are complete at a data cut ending with the month through."""
    conv = ((m.get("type_params") or {}).get("conversion_type_params") or {}) if m.get("type") == "conversion" else {}
    w = WINDOW.match(str(conv.get("window", "")))
    if not w:
        return through
    days = int(w[1]) * {"day": 1, "week": 7, "month": 31}[w[2]]
    cut = datetime.date.fromisoformat(month_end(through))
    ym = through
    while datetime.date.fromisoformat(month_end(ym)) + datetime.timedelta(days=days) > cut:
        ym = F.shift(ym, -1)
    return ym


def approved_metrics(log: "T.Log") -> dict[str, dict]:
    """The metric definitions the approved tree uses, from the run folder each approving proposal came from.
    A later approval of the same metric name replaces the earlier definition."""
    out: dict[str, dict] = {}
    for p in log.proposals:
        if p.get("status") != "approved" or not p.get("source"):
            continue
        f = log.root / p["source"] / "metrics.yml"
        defs = {m["name"]: m for m in (yaml.safe_load(f.read_text()) or {}).get("metrics", [])} if f.exists() else {}
        want = []
        for c in p["changes"]:
            x = c.get("add_node") or c.get("change_node") or {}
            if x.get("metric"):
                want.append(x["metric"])
            if x.get("formula"):
                want += sorted(F.refs(x["formula"])[1])
        stack = list(want)
        while stack:
            name = stack.pop(0)
            if name in defs:
                out[name] = defs[name]
                stack += metric_deps(defs[name])
    return out


LIVE = "if_live_accounts"  # an internal metric: the accounts live in each period, for zero-filling summed metrics
INTERNAL = "if_"  # internal metrics' prefix: code's own, never the agent's and never proposed


def twin_of(name: str, metrics: dict, out: dict) -> str:
    """The monthly series a metric over a trailing window sums, for the unusual-move rule: a cumulative metric's
    measure, and a ratio of such metrics as the ratio of their monthly measures. Adds the internal definitions it needs
    to out and returns the series' name, which is the metric itself when it has no window."""
    m = metrics[name]
    tp = m.get("type_params") or {}
    if m.get("type") == "cumulative":
        if ref_name(tp.get("metric")):
            return twin_of(ref_name(tp["metric"]), metrics, out)
        t = {"name": f"{INTERNAL}{name}_monthly", "type": "simple", "type_params": {"measure": tp["measure"]},
             "config": {"meta": {**m["config"]["meta"], "grain": "month", "unit": ""}}}
        if m.get("filter"):
            t["filter"] = m["filter"]
        out[t["name"]] = t
        return t["name"]
    if m.get("type") == "ratio":
        parts = {}
        for k in ("numerator", "denominator"):
            ref = tp[k]
            tw = twin_of(ref_name(ref), metrics, out)
            parts[k] = tw if isinstance(ref, str) else {**ref, "name": tw}
        if all(ref_name(parts[k]) == ref_name(tp[k]) for k in parts):
            return name
        t = {k: v for k, v in m.items() if k not in ("name", "label", "type_params", "description")}
        t.update({"name": f"{INTERNAL}{name}_monthly", "type_params": {**tp, **parts}})
        t["config"] = {"meta": {**m["config"]["meta"], "unit": ""}}
        out[t["name"]] = t
        return t["name"]
    return name


class Session:
    def __init__(self, company: str, run: int, out: pathlib.Path, root: pathlib.Path | None = None):
        src = ROOT / "companies" / company
        self.run = RUNS[run]
        self.root = root or ROOT / "trees" / company
        self.log = T.Log(self.root)
        self.state = T.State(self.log)
        decided = [str(p["decided"]) for p in self.log.proposals if p.get("decided")]
        self.date, self.through = max([self.run["date"], *decided]), self.run["through"]
        self.out = out
        self.memo = (src / "memo.md").read_text()
        self.semantic = (src / "dbt" / "models" / "semantic_models.yml").read_text()
        self.agg = {m["name"]: m.get("agg") for sm in yaml.safe_load(self.semantic)["semantic_models"] for m in sm.get("measures") or []}
        self.scratch = pathlib.Path(tempfile.mkdtemp(prefix="if-agent-"))
        shutil.copytree(src / "dbt", self.scratch / "dbt", ignore=shutil.ignore_patterns("target", "logs", "metrics"))
        (self.scratch / "dbt" / "models" / "metrics").mkdir()
        (self.scratch / "tmp").mkdir()
        shutil.copy(src / f"run{run}" / "warehouse.duckdb", self.scratch / "warehouse.duckdb")
        self.metric_file = self.scratch / "dbt" / "models" / "metrics" / "agent.yml"
        self.approved = approved_metrics(self.log)  # name -> definition, as the approved tree has it
        self.metrics: dict[str, dict] = dict(self.approved)  # name -> definition: the approved ones plus the agent's
        self.values: dict[str, dict[str, float | None]] = {}  # name -> {YYYY-MM: display value}
        self.incomplete: dict[str, list[str]] = {}  # name -> months left out because they aren't complete yet
        self._by_account: dict[str, dict] = {}
        self._dims: dict | None = None
        self.nodes: dict[int, dict] = {}
        ever = [c["add_node"]["node"] for p in self.log.proposals for c in p["changes"] if "add_node" in c]
        self.next_node = max(ever, default=0) + 1  # a node's number is never reused
        self.targets: dict[int, dict] = {}
        self.drivers: dict[str, dict] = {}
        self.submitted: list[dict] | None = None
        self._assignments: dict | None = None
        self.internal: dict[str, dict] = {}  # code's own metrics (INTERNAL prefix), kept in the metric file once used

    # ---------- Node values at this cut ----------
    def node_values(self, state: "T.State | None" = None) -> "T.Values":
        """Every approved node metric and the monthly series behind each trailing one, queried on this run's data."""
        state = state or self.state
        extra, twins = {}, {}
        for n, x in state.nodes.items():
            if x.get("metric") in self.approved:
                twins[n] = twin_of(x["metric"], self.approved, extra)
        self.internal.update(extra)
        defs = {**self.approved, **extra}
        series = self._query(defs) if defs else {}
        return T.Values(state, series, self.through, defs, twins)

    # ---------- Reading ----------
    def read_memo(self) -> str:
        return self.memo

    def read_metric_layer(self) -> str:
        return (f"The data run through {self.through}. Billing history starts in January 2023. A quarterly metric's value "
                f"sits at the quarter's last month: Q2 2025 is 2025-06.\n\n"
                f"# The data team's semantic models\n\n{self.semantic}")

    # ---------- Metrics ----------
    def _clean(self, s: str) -> str:
        """A MetricFlow or dbt failure as the agent should see it: the message, without the traceback, terminal
        colors, timestamps, or scratch paths."""
        s = re.sub(r"\x1b\[[0-9;]*m", "", s).replace(str(self.scratch), "")
        keep = [re.sub(r"^\d\d:\d\d:\d\d\s+", "", ln) for ln in s.splitlines()
                if ln.strip() and not ln.startswith(("Traceback", "  File ", "    ")) and not set(ln.strip()) <= set("^~")]
        keep = [ln for ln in keep if not ln.startswith(("Running with dbt", "Registered adapter", "Unable to do partial parsing"))]
        return "\n".join(keep)[-2000:]

    def _write_metrics(self, metrics: dict[str, dict]) -> None:
        """The scratch project's metric file: the given metrics, plus every internal metric this session has used. Internal
        metrics stay once added, since dbt's partial parsing can keep a stale reference when a metric and one it reads
        leave the file together."""
        allm = {**self.internal, **metrics}
        self.metric_file.write_text(yaml.safe_dump({"metrics": list(allm.values())}, sort_keys=False, allow_unicode=True))

    def _layer(self, metrics: dict[str, dict], req: dict) -> dict:
        """Write the metric file and run one request through MetricFlow in the scratch project."""
        self._write_metrics(metrics)
        req = {"start": FIRST_QUERY, "end": month_end(self.through), **req}
        env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(self.scratch), "TMPDIR": str(self.scratch / "tmp"),
               "LANG": "en_US.UTF-8"}  # no API key or other secret for a metric file's Jinja to read
        res = subprocess.run([sys.executable, str(METRIC_LAYER), str(self.scratch / "dbt"), str(self.scratch / "warehouse.duckdb"),
                              json.dumps(req)], capture_output=True, text=True, env=env, cwd=self.scratch)
        if res.returncode:
            raise ToolError("MetricFlow refused the metrics:\n" + self._clean(res.stderr or res.stdout))
        return json.loads(res.stdout.strip().splitlines()[-1])

    def _key(self, name: str, grain: str, period: str) -> str | None:
        """A period's month as the tree keys it, or None when the period isn't complete at the data cut."""
        ym = quarter_end(period[:7]) if grain == "quarter" else period[:7]
        return None if ym > complete_through(self.metrics[name], self.through) else ym

    def _parts(self, name: str) -> tuple[str, str] | None:
        """A ratio's numerator and denominator, when it divides two metrics with no filter, alias, or offset."""
        m = self.metrics[name]
        tp = m.get("type_params") or {}
        if m.get("type") != "ratio" or m.get("filter"):
            return None
        refs = [tp.get(k) for k in ("numerator", "denominator")]
        if not all(isinstance(r, str) or (isinstance(r, dict) and set(r) <= {"name"}) for r in refs):
            return None
        num, den = (ref_name(r) for r in refs)
        return (num, den) if num in self.metrics and den in self.metrics else None

    def _leaves(self, name: str, grain: str, out: set) -> None:
        parts = self._parts(name)
        if parts:
            for x in parts:
                self._leaves(x, grain, out)
        else:
            out.add((name, grain))

    def _compose(self, name: str, grain: str) -> dict:
        """Per-account values in MetricFlow's units. A ratio divides its parts here, so a period with no numerator rows reads 0
        wherever the denominator has a value. A conversion metric's account with a base event and no conversion reads 0."""
        parts = self._parts(name)
        if parts:
            num, den = (self._compose(x, grain) for x in parts)
            start = self._first(parts[0], grain)
            return {k: (num.get(k) or 0.0) / d for k, d in den.items() if d and start and k[1] >= start}
        raw = self._by_account[(name, grain)]
        if self.metrics[name].get("type") == "conversion":
            return {k: (0.0 if v is None else v) for k, v in raw.items()}
        if self._additive(name):
            cut, start = complete_through(self.metrics[name], self.through), self._first(name, grain)
            return {**{k: 0.0 for k in self._live(grain) if start and start <= k[1] <= cut},
                    **{k: (0.0 if v is None else v) for k, v in raw.items()}}
        return raw

    def _first(self, name: str, grain: str) -> str | None:
        """The first period any account has rows for a metric: before it the data don't exist yet, so nothing reads 0."""
        parts = self._parts(name)
        if parts:
            return self._first(parts[0], grain)
        raw = self._by_account[(name, grain)]
        return min((k[1] for k, v in raw.items() if v is not None), default=None)

    def _additive(self, name: str) -> bool:
        """A simple or cumulative metric that sums or counts rows, so a live account with no rows in a period has 0."""
        m = self.metrics[name]
        tp = m.get("type_params") or {}
        if m.get("type") not in ("simple", "cumulative"):
            return False
        measure = ref_name(tp.get("measure"))
        if measure is None and tp.get("metric"):  # a cumulative metric over another metric
            inner = ref_name(tp["metric"])
            return inner in self.metrics and self._additive(inner)
        return self.agg.get(measure) in ("sum", "count", "count_distinct", "sum_boolean")

    def _live(self, grain: str) -> set:
        """The (account, period) pairs where the account was live: it has a month-end ARR row in the period."""
        key = (LIVE, grain)
        if key not in self._by_account:
            live = {"name": LIVE, "label": "Live accounts", "description": "Accounts with a month-end ARR row.", "type": "simple",
                    "type_params": {"measure": "active_accounts"}, "config": {"meta": {"format": "number", "grain": grain}}}
            self.internal[LIVE] = live
            raw = self._layer(self.metrics, {"metrics": {LIVE: grain}, "group_by": ["account"]})[LIVE]
            cols = raw["columns"]
            ti, ai = next(i for i, c in enumerate(cols) if c.startswith("metric_time")), cols.index("account")
            self._by_account[key] = {(row[ai], quarter_end(row[ti][:7]) if grain == "quarter" else row[ti][:7]): 1.0
                                     for row in raw["rows"]}
        return set(self._by_account[key])

    def by_account(self, names: list[str]) -> dict[str, dict[tuple[str, str], float | None]]:
        """Each metric per account and period, at its own grain, in display units: {name: {(account, YYYY-MM): value}}."""
        need: set = set()
        for n in names:
            self._leaves(n, self.metrics[n]["config"]["meta"]["grain"], need)
        for grain in ("month", "quarter"):
            todo = sorted(x for x, g in need if g == grain and (x, g) not in self._by_account)
            if not todo:
                continue
            raw = self._layer(self.metrics, {"metrics": {x: grain for x in todo}, "group_by": ["account"]})
            for x in todo:
                cols = raw[x]["columns"]
                ti, ai, vi = next(i for i, c in enumerate(cols) if c.startswith("metric_time")), cols.index("account"), cols.index(x)
                out = {}
                for row in raw[x]["rows"]:
                    ym = self._key(x, grain, row[ti])
                    if ym is not None:
                        out[(row[ai], ym)] = row[vi]
                self._by_account[(x, grain)] = out
        res = {}
        for n in names:
            meta = self.metrics[n]["config"]["meta"]
            res[n] = {k: (None if v is None else v * SCALE[meta["format"]]) for k, v in self._compose(n, meta["grain"]).items()}
        return res

    def assignments(self) -> dict[str, dict[str, tuple[str, str]]]:
        """Each experiment's assigned accounts, from the semantic model that records them (the one with experiment and
        variant dimensions): {experiment: {account: (variant, YYYY-MM assigned)}}."""
        if self._assignments is None:
            sm = next((m for m in yaml.safe_load(self.semantic)["semantic_models"]
                       if {"experiment", "variant"} <= {d["name"] for d in m.get("dimensions") or []} and m.get("measures")), None)
            self._assignments = {}
            if sm:
                entity = next(e["name"] for e in sm["entities"] if e["type"] == "primary")
                name = f"{INTERNAL}assigned"
                defn = {"name": name, "type": "simple", "type_params": {"measure": sm["measures"][0]["name"]},
                        "config": {"meta": {"format": "number", "grain": "month"}}}
                self.internal[name] = defn
                raw = self._layer(self.metrics, {"metrics": {name: "month"},
                                  "group_by": ["account", f"{entity}__experiment", f"{entity}__variant"]})[name]
                cols = raw["columns"]
                ti = next(i for i, c in enumerate(cols) if c.startswith("metric_time"))
                ai, ei, vi = cols.index("account"), cols.index(f"{entity}__experiment"), cols.index(f"{entity}__variant")
                for row in raw["rows"]:
                    self._assignments.setdefault(row[ei], {})[row[ai]] = (row[vi], row[ti][:7])
        return self._assignments

    def account_dimensions(self, dims: dict[str, str]) -> dict[str, dict]:
        """Each account's attributes: {account: {plain name: value}}."""
        if self._dims is None:
            raw = self._layer(self.metrics, {"metrics": {}, "dimensions": ["account", *dims.values()]})["_dimensions"]
            cols = raw["columns"]
            self._dims = {}
            for row in raw["rows"]:
                rec = dict(zip(cols, row))
                self._dims[rec["account"]] = {k: (str(rec[v])[:7] if rec[v] is not None and k == "signup_month" else rec[v])
                                              for k, v in dims.items()}
        return self._dims

    def _query(self, metrics: dict[str, dict]) -> dict[str, dict]:
        raw = self._layer(metrics, {"metrics": {n: m["config"]["meta"]["grain"] for n, m in metrics.items()}})
        out = {}
        for n, series in raw.items():
            meta = metrics[n]["config"]["meta"]
            k, last = SCALE[meta["format"]], complete_through(metrics[n], self.through)
            out[n], self.incomplete[n] = {}, []
            for p, v in series.items():
                ym = quarter_end(p[:7]) if meta["grain"] == "quarter" else p[:7]
                if ym > last:
                    self.incomplete[n].append(ym)
                    continue
                out[n][ym] = None if v is None else v * k
        return out

    def define_metrics(self, text: str) -> str:
        if "{%" in text or "env_var" in text:
            raise ToolError("Metric files take no Jinja beyond MetricFlow's {{ Dimension(...) }} filters.")
        for m in re.finditer(r"\{\{", text):
            if not JINJA_OK.match(text, m.start()):
                raise ToolError("Metric files take no Jinja beyond MetricFlow's {{ Dimension(...) }}, {{ TimeDimension(...) }}, "
                                "{{ Entity(...) }}, and {{ Metric(...) }} filters.")
        try:
            doc = yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise ToolError(f"Not valid YAML: {e}")
        if not isinstance(doc, dict) or set(doc) != {"metrics"} or not isinstance(doc["metrics"], list) or not doc["metrics"]:
            raise ToolError("Send a YAML document with one top-level key, metrics, holding a list of metric definitions.")
        names = []
        for m in doc["metrics"]:
            if not isinstance(m, dict):
                raise ToolError("Each entry under metrics must be a metric definition.")
            name = m.get("name")
            if not isinstance(name, str) or not NAME.match(name):
                raise ToolError(f"Metric name {name!r} must be lowercase letters, digits, and underscores, starting with a letter.")
            if name in names:
                raise ToolError(f"{name} is defined twice in this call.")
            if name.startswith(INTERNAL):
                raise ToolError(f"Metric names starting with {INTERNAL} are kept for code's own metrics.")
            meta = (m.get("config") or {}).get("meta") or {}
            bad = ([] if meta.get("format") in SCALE else ["config.meta.format must be usd, pct, or number"]) + (
                [] if meta.get("grain") in GRAINS else ["config.meta.grain must be month or quarter"])
            if bad:
                raise ToolError(f"{name}: " + ", and ".join(bad) + ".")
            if not isinstance(meta.get("unit", ""), str):
                raise ToolError(f"{name}: config.meta.unit must be a string; use \"\" for none.")
            meta.setdefault("unit", "")
            names.append(name)
        before = dict(self.metrics)
        merged = dict(self.metrics)
        merged.update({m["name"]: m for m in doc["metrics"]})
        try:
            values = self._query(merged)
        except ToolError:
            self._write_metrics(before)
            raise
        self.metrics, self.values = merged, values
        self._by_account = {k: v for k, v in self._by_account.items() if k[0] not in names}
        lines = []
        for n in names:
            meta = self.metrics[n]["config"]["meta"]
            series = [(p, v) for p, v in sorted(self.values.get(n, {}).items()) if v is not None]
            replaced = " (replaces the earlier definition)" if n in before else ""
            if not series:
                lines.append(f"{n}{replaced}: parses, but returns no values through {self.through}.")
                continue
            vals = ", ".join(f"{p} {fmt(v, meta['format'])}" for p, v in series)
            unit = {"usd": "$M", "pct": "percent", "number": "as is"}[meta["format"]]
            grain = "quarter, at each quarter's last month" if meta["grain"] == "quarter" else meta["grain"]
            late = self.incomplete.get(n) or []
            note = (f" {', '.join(late)} left out: not every account in it has had the whole window by the end of {self.through}."
                    if late and self.metrics[n].get("type") == "conversion" else "")
            lines.append(f"{n}{replaced} ({grain}, {unit}): {vals}.{note}")
        return "\n".join(lines)

    # ---------- The draft ----------
    def _node(self, n) -> dict:
        if not isinstance(n, int) or n not in self.nodes:
            raise ToolError(f"There's no node {n} in the draft.")
        return self.nodes[n]

    def node_value(self, n: int, month: str):
        node = self.nodes.get(n)
        if not node or not node.get("metric"):
            return None
        return self.values.get(node["metric"], {}).get(month)

    def metric_value(self, name: str, month: str):
        return self.values.get(name, {}).get(month)

    def latest(self, n: int, month: str | None = None) -> tuple[str, float] | None:
        """A node's latest value at or before month."""
        node = self.nodes[n]
        if not node.get("metric"):
            return None
        series = [(p, v) for p, v in sorted(self.values.get(node["metric"], {}).items()) if v is not None and p <= (month or self.through)]
        return series[-1] if series else None

    def add_node(self, a: dict) -> str:
        n = a.get("node")
        if n is not None:
            self._node(n)
        goal = bool(a.get("goal"))
        if n is None and not self.nodes and not goal:
            raise ToolError("Add the goal first; it is node 1.")
        if goal and any(v.get("goal") for k, v in self.nodes.items() if k != n):
            raise ToolError("The tree already has a goal.")
        metric, needs = a.get("metric") or None, a.get("needs") or None
        if bool(metric) == bool(needs):
            raise ToolError("Give a node either a metric or the data it needs, not both.")
        if metric and metric not in self.metrics:
            raise ToolError(f"No metric named {metric}. Define it with define_metrics first.")
        if a.get("better") not in ("up", "down"):
            raise ToolError("better must be up or down.")
        for k in ("name", "definition", "owner", "grain"):
            if not str(a.get(k) or "").strip():
                raise ToolError(f"A node needs a {k}.")
        if n is None:
            n = self.next_node
            self.next_node += 1
        old = self.nodes.get(n, {})
        node = {"name": a["name"].strip(), "goal": goal, "definition": a["definition"].strip(), "owner": a["owner"].strip(),
                "grain": a["grain"].strip(), "better": a["better"]}
        node["metric" if metric else "needs"] = metric or needs.strip()
        if old.get("formula"):
            node["formula"] = old["formula"]
        self.nodes[n] = node
        verb = "Updated" if old else "Added"
        if metric:
            last = self.latest(n)
            return f"{verb} node {n}, {node['name']}. Latest value: {fmt(last[1], self.metrics[metric]['config']['meta']['format'])} in {last[0]}." if last else f"{verb} node {n}, {node['name']}."
        return f"{verb} node {n}, {node['name']}, not measured: it needs {node['needs']}."

    def _formula_links(self, extra: tuple[int, str] | None = None) -> list[tuple[int, int]]:
        links = []
        for p, node in self.nodes.items():
            src = extra[1] if extra and extra[0] == p else node.get("formula")
            if src:
                links += [(t, p) for t in F.terms(src)]
        return links

    def set_formula(self, n: int, src: str) -> str:
        node = self._node(n)
        src = (src or "").strip()
        if not src:
            node.pop("formula", None)
            return f"Removed node {n}'s formula."
        try:
            tree = F.parse(src)
            nodes, metrics = F.refs(src)
        except ValueError as e:
            raise ToolError(f"Can't read the formula: {e}")
        missing = sorted(x for x in nodes if x not in self.nodes)
        if missing:
            raise ToolError(f"The formula uses nodes not in the draft: {missing}.")
        unknown = sorted(x for x in metrics if x not in self.metrics)
        if unknown:
            raise ToolError(f"The formula uses metrics not defined yet: {unknown}.")
        kids = F.terms(src)
        if n in kids:
            raise ToolError(f"A node's formula can use its own value only lagged, such as {{{n}}}[-12].")
        if not kids:
            raise ToolError("A formula adds up from its children, so it needs at least one node term without a lag.")
        graph: dict[int, list[int]] = {}
        for child, parent in self._formula_links((n, src)):
            graph.setdefault(child, []).append(parent)

        def reaches(a: int, b: int, seen=frozenset()) -> bool:
            return a == b or any(reaches(x, b, seen | {a}) for x in graph.get(a, []) if x not in seen)

        if any(reaches(n, k) for k in kids):
            raise ToolError("That formula makes a loop: a node can't add up, through formulas, from itself.")
        node["formula"] = src
        if not node.get("metric"):
            return f"Set node {n}'s formula. Node {n} isn't measured, so the formula can't be checked against data."
        fmt_ = self.metrics[node["metric"]]["config"]["meta"]["format"]
        gaps = []
        for p in sorted(self.values.get(node["metric"], {})):
            v = self.node_value(n, p)
            f = F.evaluate(tree, p, self.node_value, self.metric_value)
            if v is not None and f is not None:
                gaps.append((p, f - v))
        if not gaps:
            return f"Set node {n}'s formula. No month has every input yet, so it can't be checked."
        off = [(p, g) for p, g in gaps if abs(g) > TOLERANCE]
        span = f"{gaps[0][0]} to {gaps[-1][0]}"
        if not off:
            return f"Set node {n}'s formula. It reconciles every month from {span} (largest gap {max(abs(g) for _, g in gaps):.4f})."
        shown = ", ".join(f"{p} {g:+.4f}" for p, g in off[:8])
        return (f"Set node {n}'s formula, but it doesn't reconcile: {len(off)} of {len(gaps)} months from {span} are off "
                f"(formula minus metric, in node {n}'s units): {shown}{' ...' if len(off) > 8 else ''}.")

    def set_target(self, a: dict) -> str:
        n = a.get("node")
        node = self._node(n)
        start, by = str(a.get("from", "")), str(a.get("by", ""))
        if not MONTH.match(start) or not MONTH.match(by) or start >= by:
            raise ToolError("from and by are months as YYYY-MM, with from before by.")
        snapped = ""
        if node.get("metric") and self.metrics[node["metric"]]["config"]["meta"]["grain"] == "quarter":
            qs, qb = quarter_end(start), quarter_end(by)
            if (qs, qb) != (start, by):
                snapped = f" Node {n} is quarterly, so its target sits at each quarter's last month: {qs} and {qb}."
            start, by = qs, qb
            if start >= by:
                raise ToolError("from and by fall in the same quarter.")
        try:
            value = float(a["value"])
        except (KeyError, TypeError, ValueError):
            raise ToolError("value must be a number, in the metric's display units.")
        docs = a.get("docs") or []
        if not docs or not all(isinstance(d, dict) and str(d.get("title", "")).strip() and str(d.get("by", "")).strip() for d in docs):
            raise ToolError("docs lists each document that set the target, with its title and who wrote it.")
        self.targets[n] = {"value": int(value) if value.is_integer() else value, "from": start, "by": by,
                           "docs": [{"title": d["title"].strip(), "by": d["by"].strip()} for d in docs]}
        msg = f"Set node {n}'s target: {fmt(value, self._format(n))} by {by}, counting from {start}"
        at = self.latest(n, start) if node.get("metric") else None
        return msg + (f", when it was {fmt(at[1], self._format(n))} ({at[0]})." if at else ".") + snapped

    def _format(self, n: int) -> str:
        m = self.nodes[n].get("metric")
        return self.metrics[m]["config"]["meta"]["format"] if m else "number"

    def add_driver(self, a: dict) -> str:
        src, dst = a.get("from"), a.get("to")
        self._node(src)
        self._node(dst)
        if src == dst:
            raise ToolError("A driver joins two different nodes.")
        if a.get("sign") not in ("+", "-"):
            raise ToolError("sign is + or -.")
        if not str(a.get("statement", "")).strip():
            raise ToolError("A driver needs a statement.")
        key = f"{src}→{dst}"
        self.drivers[key] = {"from": src, "to": dst, "statement": a["statement"].strip(), "sign": a["sign"]}
        return f"Added driver {key}."

    def remove(self, item: str) -> str:
        m = ITEM.match(item.strip()) or re.match(r"^(formula)\s+(\S+)$", item.strip())
        if not m:
            raise ToolError("Name an item as node N, formula N, target N, or driver A→B.")
        kind, key = m[1], m[2]
        if kind == "driver":
            if key not in self.drivers:
                raise ToolError(f"There's no driver {key}.")
            del self.drivers[key]
            return f"Removed driver {key}."
        n = int(key) if key.isdigit() else None
        self._node(n)
        if kind == "formula":
            self.nodes[n].pop("formula", None)
            return f"Removed node {n}'s formula."
        if kind == "target":
            if n not in self.targets:
                raise ToolError(f"Node {n} has no target.")
            del self.targets[n]
            return f"Removed node {n}'s target."
        users = [p for p, node in self.nodes.items() if p != n and node.get("formula") and n in F.refs(node["formula"])[0]]
        if users:
            raise ToolError(f"Node {n} is in the formula of node(s) {users}. Change those first.")
        del self.nodes[n]
        self.targets.pop(n, None)
        for k in [k for k, d in self.drivers.items() if n in (d["from"], d["to"])]:
            del self.drivers[k]
        return f"Removed node {n}, with its target and drivers. Its number isn't reused."

    # ---------- Deciders and proposals ----------
    def feeds(self, n: int) -> list[int]:
        """The nodes n feeds directly: through their formulas and through drivers."""
        out = [p for c, p in self._formula_links() if c == n]
        out += [d["to"] for d in self.drivers.values() if d["from"] == n]
        return list(dict.fromkeys(out))

    def goal(self) -> int | None:
        return next((k for k, v in self.nodes.items() if v.get("goal")), None)

    def decider(self, kind: str, key) -> str:
        """Who decides a change, by the spec's Changes table, for the tree as drafted."""
        if kind == "node":
            return "Leadership"  # a first draft has no parent node whose owner could take ownership
        if kind == "driver":
            return self.nodes[self.drivers[key]["to"]]["owner"]
        g = self.goal()
        if key == g or g in self.feeds(key):
            return "Leadership"
        owners = list(dict.fromkeys(self.nodes[p]["owner"] for p in self.feeds(key)))
        return " and ".join(owners) if owners else self.nodes[key]["owner"]

    def submit(self, proposals: list[dict]) -> str:
        if not self.nodes:
            raise ToolError("The draft has no nodes.")
        formula_links = set(self._formula_links())
        dup = [k for k, d in self.drivers.items() if (d["from"], d["to"]) in formula_links]
        if dup:
            raise ToolError(f"These drivers repeat a link a formula already makes: {dup}. A formula's links are by definition; remove the drivers.")
        draft = {("node", str(n)) for n in self.nodes} | {("target", str(n)) for n in self.targets} | {("driver", k) for k in self.drivers}
        seen, problems, grouped = set(), [], []
        for i, p in enumerate(proposals or [], 1):
            if not str(p.get("title", "")).strip() or not str(p.get("summary", "")).strip():
                problems.append(f"Proposal {i} needs a title and a summary.")
            items = []
            for it in p.get("items") or []:
                m = ITEM.match(str(it).strip())
                key = (m[1], m[2]) if m else None
                if not key or key not in draft:
                    problems.append(f"Proposal {i}: {it!r} isn't in the draft. Name items as node N, target N, or driver A→B.")
                elif key in seen:
                    problems.append(f"Proposal {i}: {it} is already in an earlier proposal.")
                else:
                    seen.add(key)
                    items.append(key)
            if not items:
                problems.append(f"Proposal {i} has no items.")
            grouped.append(items)
        left = sorted(draft - seen)
        if left:
            problems.append("Not in any proposal: " + ", ".join(f"{k} {v}" for k, v in left) + ".")
        if problems:
            raise ToolError("\n".join(problems))
        out, known = [], set()
        for i, (p, items) in enumerate(zip(proposals, grouped), 1):
            who = {(k, v): self.decider(k, int(v) if k != "driver" else v) for k, v in items}
            if len(set(who.values())) > 1:
                problems.append(f"Proposal {i} needs more than one decider; split it: "
                                + "; ".join(f"{k} {v}: {d}" for (k, v), d in who.items()) + ".")
            adds = {int(v) for k, v in items if k == "node"}
            for k, v in items:
                need = set()
                if k == "node":
                    f = self.nodes[int(v)].get("formula")
                    need = F.refs(f)[0] if f else set()
                elif k == "target":
                    need = {int(v)}
                else:
                    need = {self.drivers[v]["from"], self.drivers[v]["to"]}
                early = sorted(need - known - adds)
                if early:
                    problems.append(f"Proposal {i}: {k} {v} uses node(s) {early}, which no earlier proposal adds.")
            known |= adds
            out.append((p, items, next(iter(who.values()))))
        if problems:
            raise ToolError("\n".join(problems))
        self.submitted = []
        first = self.log.next_id("P")
        for i, (p, items, who) in enumerate(out, first):
            changes = []
            for n in sorted(int(v) for k, v in items if k == "node"):
                node = self.nodes[n]
                c = {"node": n, "name": node["name"]}
                if node.get("goal"):
                    c["goal"] = True
                c.update({k: node[k] for k in ("definition", "owner", "grain", "better")})
                c.update({k: node[k] for k in ("metric", "needs", "formula") if node.get(k)})
                changes.append({"add_node": c})
            for n in sorted(int(v) for k, v in items if k == "target"):
                changes.append({"set_target": {"node": n, **self.targets[n]}})
            for key in [v for k, v in items if k == "driver"]:
                d = self.drivers[key]
                changes.append({"add_driver": {"driver": key, "statement": d["statement"], "sign": d["sign"]}})
            self.submitted.append({"id": f"P{i}", "origin": f"run {self.run['run']}", "title": p["title"].strip(),
                                   "summary": p["summary"].strip(), "proposed": self.date, "status": "pending",
                                   "decider": who, "changes": changes})
        self.write()
        return "Submitted " + "; ".join(f"{p['id']} ({p['decider']}): {p['title']}" for p in self.submitted) + "."

    # ---------- Output ----------
    def used_metrics(self) -> list[str]:
        want = [n["metric"] for n in self.nodes.values() if n.get("metric")]
        for n in self.nodes.values():
            if n.get("formula"):
                want += sorted(F.refs(n["formula"])[1])
        order, stack = [], list(want)
        while stack:
            m = stack.pop(0)
            if m in order or m not in self.metrics:
                continue
            order.append(m)
            stack += metric_deps(self.metrics[m])
        return [m for m in self.metrics if m in order]

    def write(self) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        head = (f"# Run {self.run['run']}'s proposals, all pending, in the proposal log's schema. Nothing here is decided yet.\n")
        (self.out / "proposals.yaml").write_text(head + yaml.safe_dump(self.submitted, sort_keys=False, allow_unicode=True, width=110))
        metrics = [self.metrics[m] for m in self.used_metrics()]
        (self.out / "metrics.yml").write_text(
            f"# The MetricFlow metrics run {self.run['run']}'s proposals use. Approving a proposal writes the ones it uses to the company's models/metrics/.\n"
            + yaml.safe_dump({"metrics": metrics}, sort_keys=False, allow_unicode=True, width=110))
        (self.out / "run.yaml").write_text(yaml.safe_dump(self.run, sort_keys=False))


def reconcile_check(company: str, root: pathlib.Path, log: "T.Log"):
    """For the decider of a metric change: a function (tree after the change, node) that says whether every formula the
    node sits in reconciles on the latest run's data. It reads the metric definitions of every proposal so far, pending
    ones included, and queries MetricFlow once, on first use."""
    cache: dict = {}

    def check(after: "T.State", n: int) -> bool:
        if "values" not in cache:
            run = max([r["run"] for r in log.runs] or [1])
            s = Session(company, run, root / f"run{run}", root)
            defs = dict(s.approved)
            for p in log.proposals:
                f = log.root / str(p.get("source") or "") / "metrics.yml"
                if p.get("source") and f.exists():
                    defs.update({m["name"]: m for m in (yaml.safe_load(f.read_text()) or {}).get("metrics", [])})
            cache["values"] = (s._query(defs), s.through)
        series, through = cache["values"]
        V = T.Values(after, series, through)
        return all(not (V.reconcile(p) or {}).get("off") for p in T.formulas_with(after, n))

    return check
