"""The goal-tree agent, one phase of one company's run.

    uv run agent/agent.py trap 1 draft     loop steps 1 to 3: draft, map, and hypothesize
    uv run agent/agent.py trap 1 test      loop steps 4 and 5: work the queue and propose the research
    uv run agent/agent.py trap 2 land      run 2's data land: code marks unusual moves and raises questions (no model)

The draft phase reads the strategy memo and the data team's semantic models, drafts the tree with numbered nodes
and the memo's targets, writes one MetricFlow metric per node, puts formulas on nodes that add up from their
children, states every other link as a driver, and submits it all as pending proposals. The test phase works the
approved tree's queue in the order code sets, one agent session per driver to test or unusual move to explain (see
testing.py), and submits its research, initiatives, and metric changes as pending proposals. From run 2, the land
phase comes first (see landing.py). Each phase writes to <root>/run<N>/<phase>/, and agent/approve.py moves what it
wrote into the log.

The agent's only tools are the ones defined here (see session.py for what they reach): built-in tools are off, no
settings load from the machine, and the agent never learns which company it's on. A session stops when it passes
its budget, which the SDK prices at API rates whichever credential runs it.

Credentials: an API key from ANTHROPIC_API_KEY or the file named by INSIGHT_FACTORY_KEY_FILE (default
~/.config/insight-factory/anthropic_api_key). For the author's local testing only, --auth subscription runs on a
Claude subscription token from CLAUDE_CODE_OAUTH_TOKEN or ~/.config/insight-factory/claude_oauth_token.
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

import landing
import testing
from session import ROOT, RUNS, Session, ToolError

MODEL = "claude-opus-5-5"
EFFORT = "high"
MAX_TURNS = 60
MAX_BUDGET_USD = 1.25  # the draft phase
ITEM_TURNS = 30
ITEM_BUDGET_USD = 0.50  # one queue item in the test phase
RUN_BUDGET_USD = 4.00  # the whole test phase: it stops starting items past this

SYSTEM = """You are the goal-tree agent for a company. You draft its goal tree from its strategy memo and map each node to the company's metric layer. A person approves every change you propose.

The tree
- Each node is a business quantity. Code numbers it when you add it. Add the goal first; it is node 1.
- Each node gets a business definition: one sentence, an owning team, a grain, and which direction is better.
- Each node gets one MetricFlow metric built from the measures in the semantic models. If no measure can build it, the node stays not measured: leave out the metric and name the data it needs.
- Where a node adds up from its children by definition, put the formula on the parent. A formula's terms are nodes; it may also use a metric that isn't a node.
- A link that holds by definition, such as a total and its parts, is a formula, not a driver.
- State every other link between two nodes as a driver: a testable statement that one node moves another, with an expected sign, named by its nodes, such as 8→6. Don't test drivers yet.
- Set targets only where the memo sets them: a round-number value, the month it counts from, the month it is due, and the document that set it.

Metrics
- define_metrics checks definitions with MetricFlow and returns their values through the run's last month. Use this version's syntax:

  metrics:
    - name: orders                    # one measure
      label: Orders
      type: simple
      type_params: {measure: orders}
      config:
        meta: {format: number, unit: "", grain: month}
    - name: revenue_ttm               # a measure summed over a trailing window
      label: Revenue, trailing 12 months
      type: cumulative
      type_params: {measure: revenue, cumulative_type_params: {window: 12 months, period_agg: last}}
      config:
        meta: {format: usd, unit: TTM, grain: month}
    - name: revenue_per_order         # one metric over another
      label: Revenue per order
      type: ratio
      type_params: {numerator: revenue, denominator: orders}
      config:
        meta: {format: usd, unit: per order, grain: month}
    - name: trial_conversion_7d       # the share of one event followed by another within a window
      label: Trial conversion
      type: conversion
      type_params:
        conversion_type_params: {entity: user, calculation: conversion_rate, base_measure: {name: trials}, conversion_measure: {name: purchases}, window: 7 days}
      config:
        meta: {format: pct, unit: in 7 days, grain: month}

- Every metric names its format, unit, and grain under config.meta. format is usd (shown in $M), pct (a ratio, shown in percent), or number. unit is a short label, or "". grain is month or quarter, the period its values are reported at.
- Give each metric the window the memo states its number over: a figure for a year is a trailing 12 months, while a figure for a month, a signup cohort, or a quarter keeps that grain. Nodes joined by a formula share a window, so the formula reconciles.
- Values, targets, and formulas all use the display units: $M for usd, percent for pct.

Formulas
- {n} is node n's value, {n}[-12] its value 12 months earlier, a metric name is that metric's value, and % divides by 100. Use + - * / and parentheses. set_formula reports how far the formula is from the node's metric each month. A formula should reconcile.

Proposals
- When the draft is done, submit it with submit_proposals. Each proposal is a set of changes one decider approves, with a plain-language title and a one- or two-sentence summary an executive can read. Code names the decider for each change and rejects a proposal that needs two.
- End with a short summary of the tree."""

PROMPT = {1: "It's July 2, 2025, and the data run through June 2025. Draft the goal tree from the strategy memo, map each node "
             "to a metric, and state its formulas and drivers. Then submit it as proposals."}

TEST_SYSTEM = """You are the research agent for a company's goal tree. The tree breaks the company's goal into numbered nodes, each measured by a MetricFlow metric, and links them with drivers. A driver is a testable claim that one node moves another, with an expected sign, such as "8→6: higher weekly usage raises product satisfaction." A person accepts every piece of research before it changes a driver's level.

Each session tests one driver or explains one unusual move. Your tools reach the strategy memo, the approved tree, the data team's semantic models, and the metric layer, and nothing else.

Analyses
- run_analysis builds a panel with one row per account and period from metrics grouped by account, then runs one method on it. Any metric works: a node's metric, or one you define with define_metrics, such as an account's size.
- Methods: correlation; partial correlation, holding controls fixed; and regression, the outcome on the predictor plus controls, with standard errors clustered by account. within compares each account with others in the same group, such as its segment, or with its own average (account). lag takes the predictor and controls from earlier periods.
- experiment reads a randomized experiment recorded in the data. It compares the accounts assigned to one variant with the rest on the outcome some months after assignment and on the predictor, and divides the two: the outcome's change per unit of the predictor, which the random assignment makes causal when assignment reaches the outcome only through the predictor.
- Code sets each piece of research's rung on the evidence ladder from the analysis it rests on:
  - Observed: a correlation, or a regression with no controls.
  - Adjusted: a partial correlation, a comparison within groups, or a regression with controls, including lagged and fixed-effects models.
  - Experiment: a randomized experiment.
- A driver's level is its highest rung with research for it, or against when research against it sits on that rung or higher. Inconclusive research doesn't change the level.

Research
- write_research records the research one analysis supports, for the driver you're testing. Give a direction:
  - for: the estimate has the expected sign and its 95% interval excludes zero.
  - against: the estimate has the opposite sign with an interval that excludes zero, or it sits near zero with an interval narrow enough to rule out an effect of the expected sign that would matter.
  - inconclusive: the interval is too wide to tell.
- Base the verdict on the analysis that isolates the driver best.
- Code lists what the analysis held fixed. If one of those drives both ends of the driver, so that holding it fixed removes or reverses the raw link, name it as the common cause. Leave the common cause out otherwise.
- Write each finding as one plain sentence an executive can read. Use the caveat for what a reader needs to weigh the result.
- When research delivers a research initiative from the tree, name it in delivers.
- When the data can't settle a driver but a test or study could, propose a research initiative for the team that would run it, with the month its result can be read. Propose a data initiative when the data a driver needs is missing or wrong. Don't propose business initiatives.

Unusual moves
- Code marks a month when a node changed far more than its usual month-to-month change. A session that explains a move finds out why.
- A move has a data explanation when the data stopped measuring the business the way they did before, and a business explanation when the business itself changed. read_tree shows how each formula reconciles with its metric. define_metrics with a {{ Dimension(...) }} filter splits a measure by a dimension's value.
- Record what you found with write_description: the month the move began, data, business, or unexplained, and one plain finding.
- A data explanation leads to a fix: a data initiative for the team that would fix the data, or a metric change with propose_metric_change when a metric you can define measures the node correctly. A business explanation needs no fix.

Proposals
- End by submitting everything you wrote with submit_proposals: one proposal per decider, each with a plain-language title and a one- or two-sentence summary an executive can read. Code names the decider and rejects a proposal that needs two.
- Then reply with one or two sentences: the driver's verdict, or the move's explanation, and why."""


def test_prompt(t: "testing.TestRun", q: dict, i: int, total: int) -> str:
    head = f"It's {t.s.date}, and the data run through {t.s.through}. This is item {i} of {total} in the queue.\n\n"
    if q["kind"] == "move":
        return head + t.move_context()
    d = q["id"]
    S, x = t.state, t.state.drivers[d]
    sign = {"+": "positive", "-": "negative"}[x["sign"]]
    return (head + f"Test driver {d}: \"{x['statement']}\" Expected sign: {sign}. It runs from node {x['from']} "
            f"({S.nodes[x['from']]['name']}) to node {x['to']} ({S.nodes[x['to']]['name']}).\n\n" + t.driver_context(d))


OBJ = {"type": "object", "properties": {}}
NODE_SCHEMA = {
    "type": "object",
    "properties": {
        "node": {"type": "integer", "description": "Leave out to add a node. Give a node's number to replace what the draft holds for it."},
        "name": {"type": "string"},
        "goal": {"type": "boolean", "description": "True only for the goal."},
        "definition": {"type": "string", "description": "One sentence."},
        "owner": {"type": "string", "description": "The owning team."},
        "grain": {"type": "string", "description": "Such as Month end, Month, Quarter, or Signup month."},
        "better": {"type": "string", "enum": ["up", "down"]},
        "metric": {"type": "string", "description": "A metric defined with define_metrics. Leave out if the node isn't measured."},
        "needs": {"type": "string", "description": "For a node that isn't measured: the data it needs."},
    },
    "required": ["name", "definition", "owner", "grain", "better"],
}
TARGET_SCHEMA = {
    "type": "object",
    "properties": {
        "node": {"type": "integer"},
        "value": {"type": "number", "description": "In the metric's display units."},
        "from": {"type": "string", "description": "The month of the starting value the target counts from, YYYY-MM. "
                                                  "A plan for a year counts from the last month of the year before."},
        "by": {"type": "string", "description": "The month it is due, YYYY-MM."},
        "docs": {"type": "array", "items": {"type": "object", "properties": {"title": {"type": "string"}, "by": {"type": "string"}},
                                            "required": ["title", "by"]},
                 "description": "Each document that set the target, and who wrote it."},
    },
    "required": ["node", "value", "from", "by", "docs"],
}
DRIVER_SCHEMA = {
    "type": "object",
    "properties": {"from": {"type": "integer"}, "to": {"type": "integer"}, "statement": {"type": "string"},
                   "sign": {"type": "string", "enum": ["+", "-"]}},
    "required": ["from", "to", "statement", "sign"],
}
SUBMIT_SCHEMA = {
    "type": "object",
    "properties": {"proposals": {"type": "array", "items": {
        "type": "object",
        "properties": {"title": {"type": "string"}, "summary": {"type": "string"},
                       "items": {"type": "array", "items": {"type": "string"},
                                 "description": "Such as node 4 (a node's formula comes with it), target 4, or driver 7→6. A proposal can "
                                                "use only nodes that it or an earlier proposal adds."}},
        "required": ["title", "summary", "items"]}}},
    "required": ["proposals"],
}


def text(s: str, error: bool = False) -> dict:
    out = {"content": [{"type": "text", "text": s}]}
    if error:
        out["is_error"] = True
    return out


def wrap_tools(specs: list[tuple], calls: list) -> list:
    def wrap(name, fn, blocking=False):
        async def handler(args: dict) -> dict:
            try:
                out = await asyncio.to_thread(fn, args) if blocking else fn(args)
                err = False
            except ToolError as e:
                out, err = str(e), True
            except Exception as e:  # a bug in a tool, or an argument the schema let through: report it, don't end the run
                out, err = f"The tool failed: {type(e).__name__}: {e}", True
            calls.append({"tool": name, "input": args, "output": out, "error": err})
            return text(out, err)
        return handler

    return [tool(name, desc, schema)(wrap(name, fn, blocking)) for name, desc, schema, fn, blocking in specs]


def draft_tools(s: Session) -> list[tuple]:
    return [
        ("read_memo", "Read the company's strategy memo.", OBJ, lambda a: s.read_memo(), False),
        ("read_metric_layer", "Read the data team's semantic models: the measures and dimensions metrics are built from.", OBJ,
         lambda a: s.read_metric_layer(), False),
        ("define_metrics", "Define or replace MetricFlow metrics. Checks them with MetricFlow and returns each one's values.",
         {"type": "object", "properties": {"yaml": {"type": "string", "description": "A YAML document whose one key, metrics, lists the definitions."}},
          "required": ["yaml"]}, lambda a: s.define_metrics(a["yaml"]), True),
        ("add_node", "Add a node to the draft tree, or replace one. Code assigns the number.", NODE_SCHEMA, s.add_node, False),
        ("set_formula", "Set the formula a node adds up from, or clear it with an empty formula. Reports how it reconciles.",
         {"type": "object", "properties": {"node": {"type": "integer"}, "formula": {"type": "string"}}, "required": ["node", "formula"]},
         lambda a: s.set_formula(a["node"], a["formula"]), False),
        ("set_target", "Set a node's target from the memo, replacing any it has.", TARGET_SCHEMA, s.set_target, False),
        ("add_driver", "Add a driver between two nodes, or replace its statement and sign.", DRIVER_SCHEMA, s.add_driver, False),
        ("remove_from_draft", "Remove an item from the draft: node N, formula N, target N, or driver A→B.",
         {"type": "object", "properties": {"item": {"type": "string"}}, "required": ["item"]}, lambda a: s.remove(a["item"]), False),
        ("submit_proposals", "Submit the whole draft as proposals. Every node, target, and driver goes in exactly one proposal.",
         SUBMIT_SCHEMA, lambda a: s.submit(a["proposals"]), False),
    ]


def api_key() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    path = pathlib.Path(os.environ.get("INSIGHT_FACTORY_KEY_FILE", "~/.config/insight-factory/anthropic_api_key")).expanduser()
    if not path.exists():
        sys.exit(f"No API key: set ANTHROPIC_API_KEY or save one to {path}.")
    return path.read_text().strip()


def credentials(auth: str) -> dict:
    """The environment that authenticates the CLI. The SDK passes this process's environment through to it, so this
    removes every inherited CLAUDE* and ANTHROPIC* variable (another credential, which can outrank the one given here,
    or a parent Claude Code session's settings and messaging socket) once it has read the one it needs."""
    if auth == "api":
        env = {"ANTHROPIC_API_KEY": api_key()}
    else:
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
        path = pathlib.Path("~/.config/insight-factory/claude_oauth_token").expanduser()
        if not token and path.exists():
            token = "".join(path.read_text().split())  # a token has no whitespace; a copy from a terminal can wrap it
        if not token:
            sys.exit(f"No subscription token: set CLAUDE_CODE_OAUTH_TOKEN or save one to {path} (claude setup-token makes one).")
        env = {"CLAUDE_CODE_OAUTH_TOKEN": token}
    for k in [k for k in os.environ if k.startswith(("CLAUDE", "ANTHROPIC"))]:
        del os.environ[k]
    return env


INIT_KEYS = ("tools", "mcp_servers", "model", "permissionMode", "apiKeySource", "slash_commands", "skills", "plugins")


async def session(prompt: str, system: str, specs: list[tuple], cfg: dict, turns: int, budget: float) -> dict:
    """One agent session with only the given tools. Returns its transcript, last text, result, and what it saw."""
    calls: list = []
    tools = wrap_tools(specs, calls)
    server = create_sdk_mcp_server("factory", "0.1.0", tools)
    transcript, summary, result, init = [], "", None, None
    started = time.time()
    with tempfile.TemporaryDirectory() as home:
        options = ClaudeAgentOptions(
            model=cfg["model"],
            effort=EFFORT,
            system_prompt=system,
            tools=[],
            allowed_tools=[f"mcp__factory__{t.name}" for t in tools],
            mcp_servers={"factory": server},
            strict_mcp_config=True,
            setting_sources=[],
            permission_mode="dontAsk",
            max_turns=turns,
            max_budget_usd=budget,
            cwd=home,
            env={**cfg["env"], "CLAUDE_CONFIG_DIR": home},
        )
        async for msg in query(prompt=prompt, options=options):
            if isinstance(msg, SystemMessage) and msg.subtype == "init":
                init = {k: msg.data.get(k) for k in INIT_KEYS}
            elif isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock):
                        transcript.append({"text": b.text})
                        summary = b.text
                    elif isinstance(b, ToolUseBlock):
                        transcript.append({"tool": b.name, "input": b.input})
            elif isinstance(msg, ResultMessage):
                result = msg
    return {"transcript": transcript, "calls": calls, "summary": summary, "init": init,
            "seconds": round(time.time() - started), "result": result.subtype if result else None,
            "turns": result.num_turns if result else None, "cost": result.total_cost_usd if result else None,
            "usage": result.usage if result else None}


def meta_head(company: str, run_no: int, phase: str, cfg: dict) -> dict:
    return {"company": company, "run": run_no, "phase": phase, "model": cfg["model"], "effort": EFFORT, "auth": cfg["auth"],
            "finished": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}


async def draft(company: str, run_no: int, root: pathlib.Path, out: pathlib.Path, cfg: dict) -> dict:
    s = Session(company, run_no, out, root)
    r = await session(PROMPT[run_no], SYSTEM, draft_tools(s), cfg, MAX_TURNS, MAX_BUDGET_USD)
    out.mkdir(parents=True, exist_ok=True)
    meta = {**meta_head(company, run_no, "draft", cfg), "seconds": r["seconds"], "result": r["result"], "turns": r["turns"],
            "cost_usd_estimate": r["cost"], "budget_usd": MAX_BUDGET_USD, "usage": r["usage"],
            "submitted": [p["id"] for p in s.submitted] if s.submitted else None, "agent_saw": r["init"]}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    (out / "summary.md").write_text(r["summary"].strip() + "\n")
    (out / "transcript.json").write_text(json.dumps({"agent": r["transcript"], "tool_calls": r["calls"]}, indent=2, ensure_ascii=False) + "\n")
    return meta


async def test(company: str, run_no: int, root: pathlib.Path, out: pathlib.Path, cfg: dict, only: list[str] | None) -> dict:
    s = Session(company, run_no, out, root)
    if not s.state.nodes:
        sys.exit("The approved tree is empty. Approve the draft first (agent/approve.py).")
    if any(p.get("status") == "pending" for p in s.log.proposals):
        sys.exit("The log has pending proposals. Decide them first, so the queue reads the tree as it stands.")
    if run_no > 1 and not any(r["run"] == run_no for r in s.log.runs):
        sys.exit(f"Run {run_no}'s data haven't landed: run agent/agent.py {company} {run_no} land, then agent/approve.py "
                 f"{company} ingest run{run_no}/land.")
    t = testing.TestRun(s)
    items = [q for q in t.queue() if not only or q["id"] in only or q["id"].replace(" ", "") in only]
    spent, done = 0.0, []
    (out / "items").mkdir(parents=True, exist_ok=True)
    for i, q in enumerate(items, 1):
        if spent >= RUN_BUDGET_USD:
            done.append({"item": q["id"], "result": "skipped: the run's budget is spent"})
            continue
        t.start(q)
        r = await session(test_prompt(t, q, i, len(items)), TEST_SYSTEM, testing.item_tools(t), cfg, ITEM_TURNS, ITEM_BUDGET_USD)
        fin = t.finish()
        spent += r["cost"] or 0
        rec = {"item": q["id"], "chain": q["chain"], "result": r["result"], "turns": r["turns"], "seconds": r["seconds"],
               "cost_usd_estimate": r["cost"], "dropped_unsubmitted": fin["dropped"], "summary": r["summary"].strip()}
        done.append(rec)
        name = f"{i:02d}-{q['id'].replace('→', '-').replace(' ', '-')}.json"
        (out / "items" / name).write_text(json.dumps({**rec, "init": r["init"], "usage": r["usage"], "agent": r["transcript"],
                                                      "tool_calls": r["calls"]}, indent=2, ensure_ascii=False) + "\n")
        print(json.dumps({k: rec[k] for k in ("item", "result", "turns", "seconds", "cost_usd_estimate", "dropped_unsubmitted")}), flush=True)
    t.write(out)
    meta = {**meta_head(company, run_no, "test", cfg), "cost_usd_estimate": round(spent, 4), "item_budget_usd": ITEM_BUDGET_USD,
            "run_budget_usd": RUN_BUDGET_USD, "queue": [q["id"] for q in items], "items": done,
            "submitted": [p["id"] for p in t.proposals], "research": sorted(t.research, key=lambda x: int(x[1:])),
            "initiatives": sorted(t.inits), "metric_changes": sorted(t.changes)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    (out / "summary.md").write_text("\n\n".join(f"**{d['item']}**: {d.get('summary') or d['result']}" for d in done) + "\n")
    return meta


async def run(company: str, run_no: int, phase: str, root: pathlib.Path, cfg: dict, only: list[str] | None = None) -> dict:
    out = root / f"run{run_no}" / phase
    if out.exists():
        sys.exit(f"{out} exists. Move it aside before running again.")
    if phase == "land":
        return landing.land(company, run_no, root, out)
    if phase == "draft":
        if run_no not in PROMPT:
            sys.exit(f"Run {run_no} has no draft phase.")
        return await draft(company, run_no, root, out, cfg)
    return await test(company, run_no, root, out, cfg, only)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("run", type=int, choices=sorted(RUNS))
    ap.add_argument("phase", choices=["draft", "test", "land"])
    ap.add_argument("--root", type=pathlib.Path, help="the tree's folder (default trees/<company>)")
    ap.add_argument("--model", default=MODEL, help=f"default {MODEL}")
    ap.add_argument("--auth", choices=["api", "subscription"], default=os.environ.get("INSIGHT_FACTORY_AUTH", "api"))
    ap.add_argument("--only", nargs="+", help="test phase: only these items, such as 9→7 or move2")
    args = ap.parse_args()
    cfg = {"model": args.model, "auth": args.auth, "env": credentials(args.auth) if args.phase != "land" else {}}
    root = (args.root or ROOT / "trees" / args.company).resolve()
    meta = asyncio.run(run(args.company, args.run, args.phase, root, cfg, args.only))
    print(json.dumps({k: meta.get(k) for k in ("company", "run", "phase", "model", "result", "turns", "cost_usd_estimate", "submitted",
                                                "questions", "moves") if k in meta}, ensure_ascii=False))


if __name__ == "__main__":
    main()
