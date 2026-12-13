"""Spike: run the agent on driver 7→6 for one company and save the research it writes.

The agent's only tools are the ones defined here. They read the strategy memo and the warehouse
in data/<company>/, and nothing else: built-in tools are off, no settings load from the machine,
and SQL runs read-only with file access disabled. The agent never learns which company it's on.

Usage: uv run spike/agent.py trap 1
The API key comes from ANTHROPIC_API_KEY, or the file named by INSIGHT_FACTORY_KEY_FILE
(default ~/.config/insight-factory/anthropic_api_key).
"""

import argparse
import asyncio
import datetime
import json
import os
import pathlib
import sys
import tempfile
import time

import duckdb
import numpy as np
import yaml
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolUseBlock,
    create_sdk_mcp_server,
    query,
    tool,
)

HERE = pathlib.Path(__file__).parent
MODEL = "claude-opus-5-5"
EFFORT = "high"
MAX_TURNS = 40
MAX_BUDGET_USD = 2.0

METRICS = {
    "product_satisfaction": {
        "node": "6",
        "name": "Product satisfaction",
        "definition": "Mean answer to “How satisfied are you with the product?” on a 1 to 5 scale, from the quarterly in-app survey.",
        "grain": "account and quarter",
        "built_from": "survey_quarterly: satisfaction_points / satisfaction_responses",
        "better": "up",
    },
    "bug_reports_per_account": {
        "node": "7",
        "name": "Bug reports",
        "definition": "Bug reports filed per active account per month, from the support tool.",
        "grain": "account and month",
        "built_from": "bug_reports_monthly: bug_reports",
        "better": "down",
    },
    "weekly_active_seat_share": {
        "node": "8",
        "name": "Weekly active usage",
        "definition": "Share of paid seats active in a given week, averaged over the month, in percent.",
        "grain": "account and month",
        "built_from": "seat_activity_monthly: active_seat_share",
        "better": "up",
    },
}
OTHER_VARIABLES = {"account_seats": "Paid seats on the account (account size). Not a node in the tree. From accounts: paid_seats."}
NODE_OF = {m: v["node"] for m, v in METRICS.items()}
DRIVERS = {
    "7→6": {"from": "bug_reports_per_account", "to": "product_satisfaction", "sign": "-", "statement": "More bug reports lower product satisfaction."},
    "8→6": {"from": "weekly_active_seat_share", "to": "product_satisfaction", "sign": "+", "statement": "Higher weekly usage raises product satisfaction."},
}
METHOD_RUNG = {"Correlation": "observed", "Partial correlation": "adjusted", "Comparison within groups": "adjusted", "Regression with controls": "adjusted"}

SYSTEM = """You are the research agent for a company's goal tree. The tree breaks the company's goal into numbered metrics and links them with drivers. A driver is a testable claim that one metric moves another, with an expected sign, such as "8→6: higher weekly usage raises product satisfaction."

Your tools reach the company's strategy memo and its metric layer, and nothing else. Run analyses with run_analysis, explore the data with run_sql when you need to, and record each analysis you rely on with write_research.

Code sets each piece of research's rung on the evidence ladder from its method:
- Observed: correlation.
- Adjusted: partial correlation, comparison within groups, or regression with controls (including lagged and fixed-effects models).

A driver's level is the highest rung with research for it, or against when research against it sits on that rung or higher. Inconclusive research doesn't change the level.

For each driver a piece of research tests, give a direction:
- for: the estimate has the expected sign and its 95% interval excludes zero.
- against: the estimate has the opposite sign with an interval that excludes zero, or it sits near zero with an interval narrow enough to rule out an effect of the expected sign that would matter.
- inconclusive: the interval is too wide to tell.

Name every variable a piece of research held fixed, by node number or, for a variable that isn't a node, a plain name. If one of them drives both ends of a driver, so that holding it fixed removes or reverses the raw link, name it on that test as the common cause. Leave the common cause out otherwise. Use the caveat for what a reader needs to weigh the result. Write each finding as one plain sentence an executive can read.

When you finish, reply with a short summary: the driver's level, the research behind it, and why."""

PROMPT = """It's July 2, 2025, and the data run through June 2025 (month 18; month 1 is January 2024).

Test driver 7→6: "More bug reports lower product satisfaction." Expected sign: negative."""


def text(s: str, error: bool = False) -> dict:
    out = {"content": [{"type": "text", "text": s}]}
    if error:
        out["is_error"] = True
    return out


class Session:
    """One agent run's tools, bound to one company's data directory and one output directory."""

    def __init__(self, data: pathlib.Path, out: pathlib.Path, run: int):
        self.data, self.out, self.run = data, out, run
        self.research: list[str] = []
        self.calls: list[dict] = []
        self.con = duckdb.connect(str(data / "warehouse.duckdb"), read_only=True)
        self.con.execute("SET enable_external_access = false")
        self.con.execute("SET lock_configuration = true")
        self.panel = self._panel()

    def _panel(self) -> dict:
        rows = self.con.execute(
            """
            WITH q AS (
              SELECT b.account_id, (b.month + 2) // 3 AS quarter,
                     avg(b.bug_reports) AS bug_reports_per_account,
                     avg(s.active_seat_share) AS weekly_active_seat_share
              FROM bug_reports_monthly b JOIN seat_activity_monthly s USING (account_id, month)
              GROUP BY 1, 2)
            SELECT q.account_id, q.quarter, v.satisfaction_points / v.satisfaction_responses AS product_satisfaction,
                   q.bug_reports_per_account, q.weekly_active_seat_share, a.paid_seats AS account_seats
            FROM q JOIN survey_quarterly v USING (account_id, quarter) JOIN accounts a USING (account_id)
            ORDER BY 1, 2"""
        ).fetchall()
        cols = ["account_id", "quarter", "product_satisfaction", "bug_reports_per_account", "weekly_active_seat_share", "account_seats"]
        return {c: np.array([r[i] for r in rows]) for i, c in enumerate(cols)}

    def log(self, name: str, args: dict, result: str) -> None:
        self.calls.append({"tool": name, "input": args, "output": result})

    # ---------- Analyses ----------
    def analyze(self, a: dict) -> str:
        p = self.panel
        method, y_name, x_name = a["method"], a["outcome"], a["predictor"]
        controls = list(a.get("controls") or [])
        fe = a.get("fixed_effects", "none")
        lag = int(a.get("lag_quarters", 0))
        names = [y_name, x_name] + controls
        for n in names:
            if n not in p or n in ("account_id", "quarter"):
                raise ValueError(f"Unknown variable {n!r}. Use a metric name from list_metrics or account_seats.")
        if method == "correlation" and controls:
            raise ValueError("A correlation takes no controls. Use partial_correlation or regression.")
        acct, qtr = p["account_id"], p["quarter"]
        cols = {n: p[n].astype(float) for n in names}
        if lag:
            key = {(acct[i], qtr[i]): i for i in range(len(acct))}
            idx = [(i, key.get((acct[i], qtr[i] - lag))) for i in range(len(acct))]
            idx = [(i, j) for i, j in idx if j is not None]
            cur, prev = np.array([i for i, _ in idx]), np.array([j for _, j in idx])
            cols = {n: (cols[n][cur] if n == y_name else cols[n][prev]) for n in names}
            acct = acct[cur]
        if fe == "account":
            _, inv = np.unique(acct, return_inverse=True)
            groups = inv.max() + 1
            for n in names:
                means = np.bincount(inv, cols[n]) / np.bincount(inv)
                cols[n] = cols[n] - means[inv]
        else:
            groups = 0
        y, x = cols[y_name], cols[x_name]
        n = len(y)
        z = np.column_stack([np.ones(n)] + [cols[c] for c in controls]) if fe == "none" else (
            np.column_stack([cols[c] for c in controls]) if controls else np.zeros((n, 0)))
        k = z.shape[1]
        if method in ("correlation", "partial_correlation"):
            rx = x - z @ np.linalg.lstsq(z, x, rcond=None)[0] if k else x
            ry = y - z @ np.linalg.lstsq(z, y, rcond=None)[0] if k else y
            r = float(np.corrcoef(rx, ry)[0, 1])
            dof = n - len(controls) - groups - 3
            half = 1.96 / np.sqrt(max(dof, 1))
            lo, hi = np.tanh(np.arctanh(r) - half), np.tanh(np.arctanh(r) + half)
            label = "r" if method == "correlation" else "partial r"
            rung = "observed" if method == "correlation" else "adjusted"
            return (f"{label} = {r:+.3f} (95% CI {lo:+.3f} to {hi:+.3f}), n = {n} account-quarters"
                    f"{', ' + str(groups) + ' accounts as fixed effects' if groups else ''}"
                    f"{', lag ' + str(lag) + ' quarter(s)' if lag else ''}. Rung: {rung}.")
        if method == "regression":
            X = np.column_stack([x, z])
            beta, *_ = np.linalg.lstsq(X, y, rcond=None)
            resid = y - X @ beta
            bread = np.linalg.pinv(X.T @ X)
            _, cl = np.unique(acct, return_inverse=True)
            meat = np.zeros((X.shape[1], X.shape[1]))
            for g in range(cl.max() + 1):
                s = X[cl == g].T @ resid[cl == g]
                meat += np.outer(s, s)
            G = cl.max() + 1
            adj = G / (G - 1) * (n - 1) / (n - X.shape[1] - groups)
            se = np.sqrt(np.diag(adj * bread @ meat @ bread))
            b, s = float(beta[0]), float(se[0])
            sd = float(np.std(x))
            return (f"Coefficient on {x_name}: {b:+.4f} {y_name} units per unit (95% CI {b - 1.96 * s:+.4f} to {b + 1.96 * s:+.4f}), "
                    f"or {b * sd:+.3f} per standard deviation of {x_name} ({sd:.2f}). n = {n} account-quarters, "
                    f"standard errors clustered by account{', ' + str(groups) + ' accounts as fixed effects' if groups else ''}"
                    f"{', lag ' + str(lag) + ' quarter(s)' if lag else ''}. Rung: adjusted.")
        raise ValueError(f"Unknown method {method!r}.")

    # ---------- Research ----------
    def write_research(self, a: dict) -> str:
        method = a["method"]
        if method not in METHOD_RUNG:
            raise ValueError(f"Method must be one of {list(METHOD_RUNG)}.")
        tests = a.get("tests") or []
        if not tests:
            raise ValueError("Research that tests drivers needs at least one test.")
        for t in tests:
            if t["driver"] not in DRIVERS:
                raise ValueError(f"Unknown driver {t['driver']!r}. Drivers in the tree: {list(DRIVERS)}.")
            if t["direction"] not in ("for", "against", "inconclusive"):
                raise ValueError("Direction must be for, against, or inconclusive.")
            if t.get("common_cause") and t["common_cause"] not in (a.get("held") or []):
                raise ValueError("A common cause must be something the research held fixed, named as it is in held.")
        rid = f"R{len(self.research) + 1}"
        record = {
            "id": rid,
            "author": {"agent": True, "run": self.run},
            "date": "2025-07-02",
            "method": method,
            "rung": METHOD_RUNG[method],
            "how": a["how"],
            "sample": a["sample"],
            "held": list(a.get("held") or []),
            "caveat": a.get("caveat", ""),
            "tests": [dict({"driver": t["driver"], "direction": t["direction"], "effect": t["effect"], "finding": t["finding"]},
                           **({"common_cause": t["common_cause"]} if t.get("common_cause") else {})) for t in tests],
            "analyses": [c for c in self.calls if c["tool"] in ("run_analysis", "run_sql")],
        }
        (self.out / "research").mkdir(parents=True, exist_ok=True)
        (self.out / "research" / f"{rid}.yaml").write_text(yaml.safe_dump(record, sort_keys=False, allow_unicode=True, width=120))
        self.research.append(rid)
        return f"Saved {rid} on the {METHOD_RUNG[method]} rung."


def build_tools(s: Session) -> list:
    @tool("read_memo", "Read the company's strategy memo.", {"type": "object", "properties": {}})
    async def read_memo(args: dict) -> dict:
        out = (s.data / "memo.md").read_text()
        s.log("read_memo", args, out)
        return text(out)

    @tool("list_metrics", "List the tree's metrics, how each is built from warehouse tables, the drivers in the tree, and the warehouse schema.",
          {"type": "object", "properties": {}})
    async def list_metrics(args: dict) -> dict:
        schema = s.con.execute("SELECT table_name, column_name, data_type FROM information_schema.columns ORDER BY table_name, ordinal_position").fetchall()
        tables: dict[str, list[str]] = {}
        for t, c, d in schema:
            tables.setdefault(t, []).append(f"{c} {d}")
        out = json.dumps({"metrics": METRICS, "other_variables": OTHER_VARIABLES, "drivers": DRIVERS,
                          "warehouse": tables, "months": "1 to 18, January 2024 to June 2025; quarter = (month + 2) // 3"}, indent=2, ensure_ascii=False)
        s.log("list_metrics", args, out)
        return text(out)

    @tool("run_sql", "Run one read-only SQL query (DuckDB dialect) against the warehouse. Returns at most 50 rows.",
          {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]})
    async def run_sql(args: dict) -> dict:
        try:
            cur = s.con.execute(args["sql"])
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = cur.fetchmany(51)
            lines = ["\t".join(cols)] + ["\t".join("" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v)) for v in r) for r in rows[:50]]
            out = "\n".join(lines) + ("\n(more rows not shown)" if len(rows) > 50 else "")
        except Exception as e:  # The agent reads the error and fixes its query.
            out = f"SQL error: {e}"
            s.log("run_sql", args, out)
            return text(out, error=True)
        s.log("run_sql", args, out)
        return text(out)

    @tool(
        "run_analysis",
        "Run an analysis on the account-and-quarter panel: satisfaction is quarterly, and monthly metrics are averaged to the quarter. "
        "Variables are metric names from list_metrics, plus account_seats. Methods: correlation (no controls), partial_correlation "
        "(holds the controls fixed), and regression (outcome on predictor plus controls, standard errors clustered by account). "
        "fixed_effects 'account' compares each account with its own average. lag_quarters takes the predictor and controls from that many quarters earlier.",
        {
            "type": "object",
            "properties": {
                "method": {"type": "string", "enum": ["correlation", "partial_correlation", "regression"]},
                "outcome": {"type": "string"},
                "predictor": {"type": "string"},
                "controls": {"type": "array", "items": {"type": "string"}},
                "fixed_effects": {"type": "string", "enum": ["none", "account"]},
                "lag_quarters": {"type": "integer", "minimum": 0, "maximum": 2},
            },
            "required": ["method", "outcome", "predictor"],
        },
    )
    async def run_analysis(args: dict) -> dict:
        try:
            out = s.analyze(args)
        except Exception as e:
            out = f"Analysis error: {e}"
            s.log("run_analysis", args, out)
            return text(out, error=True)
        s.log("run_analysis", args, out)
        return text(out)

    @tool(
        "write_research",
        "Record one piece of research: an analysis you rely on, with its method, what it held fixed, and its verdict on each driver it tests.",
        {
            "type": "object",
            "properties": {
                "method": {"type": "string", "enum": list(METHOD_RUNG)},
                "how": {"type": "string", "description": "One sentence on what was computed."},
                "sample": {"type": "string", "description": "Such as '412 accounts, 6 quarters'."},
                "held": {"type": "array", "items": {"type": "string"}, "description": "What the analysis held fixed: node numbers, or plain names for variables that aren't nodes."},
                "caveat": {"type": "string"},
                "tests": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "driver": {"type": "string", "description": "Such as 7→6."},
                            "direction": {"type": "string", "enum": ["for", "against", "inconclusive"]},
                            "effect": {"type": "string", "description": "The effect size with its 95% interval."},
                            "finding": {"type": "string"},
                            "common_cause": {"type": "string", "description": "Something the research held fixed that drives both ends of this driver, named as in held. Leave out if none."},
                        },
                        "required": ["driver", "direction", "effect", "finding"],
                    },
                },
            },
            "required": ["method", "how", "sample", "held", "tests"],
        },
    )
    async def write_research(args: dict) -> dict:
        try:
            out = s.write_research(args)
        except Exception as e:
            out = f"Not saved: {e}"
            s.log("write_research", args, out)
            return text(out, error=True)
        s.log("write_research", args, out)
        return text(out)

    return [read_memo, list_metrics, run_sql, run_analysis, write_research]


def api_key() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    path = pathlib.Path(os.environ.get("INSIGHT_FACTORY_KEY_FILE", "~/.config/insight-factory/anthropic_api_key")).expanduser()
    if not path.exists():
        sys.exit(f"No API key: set ANTHROPIC_API_KEY or save one to {path}.")
    return path.read_text().strip()


async def run(company: str, run_no: int) -> dict:
    data = HERE / "data" / company
    out = HERE / "results" / company / f"run{run_no}"
    if out.exists():
        sys.exit(f"{out} exists. Remove it or pick another run number.")
    out.mkdir(parents=True)
    s = Session(data, out, run_no)
    server = create_sdk_mcp_server("factory", "0.1.0", build_tools(s))
    names = [f"mcp__factory__{t}" for t in ("read_memo", "list_metrics", "run_sql", "run_analysis", "write_research")]
    with tempfile.TemporaryDirectory() as home:
        options = ClaudeAgentOptions(
            model=MODEL,
            effort=EFFORT,
            system_prompt=SYSTEM,
            tools=[],
            allowed_tools=names,
            mcp_servers={"factory": server},
            strict_mcp_config=True,
            setting_sources=[],
            permission_mode="dontAsk",
            max_turns=MAX_TURNS,
            max_budget_usd=MAX_BUDGET_USD,
            cwd=home,
            env={"ANTHROPIC_API_KEY": api_key(), "CLAUDE_CONFIG_DIR": home},
        )
        transcript, summary, result, init = [], "", None, None
        started = time.time()
        async for msg in query(prompt=PROMPT, options=options):
            if isinstance(msg, SystemMessage) and msg.subtype == "init":
                init = {k: msg.data.get(k) for k in ("tools", "mcp_servers", "model", "permissionMode", "slash_commands", "skills", "plugins")}
            elif isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock):
                        transcript.append({"text": b.text})
                        summary = b.text
                    elif isinstance(b, ToolUseBlock):
                        transcript.append({"tool": b.name, "input": b.input})
            elif isinstance(msg, ResultMessage):
                result = msg
    meta = {
        "company": company,
        "run": run_no,
        "model": MODEL,
        "effort": EFFORT,
        "finished": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "seconds": round(time.time() - started),
        "result": result.subtype if result else None,
        "turns": result.num_turns if result else None,
        "cost_usd_estimate": result.total_cost_usd if result else None,
        "usage": result.usage if result else None,
        "research": s.research,
        "agent_saw": init,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    (out / "summary.md").write_text(summary.strip() + "\n")
    (out / "transcript.json").write_text(json.dumps({"agent": transcript, "tool_calls": s.calls}, indent=2, ensure_ascii=False) + "\n")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("run", type=int)
    args = ap.parse_args()
    meta = asyncio.run(run(args.company, args.run))
    print(json.dumps({k: meta[k] for k in ("company", "run", "result", "turns", "seconds", "cost_usd_estimate", "research")}))


if __name__ == "__main__":
    main()
