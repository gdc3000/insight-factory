"""The goal-tree agent: loop steps 1 to 3 (draft, map, and hypothesize) on one company's run.

    uv run agent/agent.py trap 1

The agent reads the strategy memo and the data team's semantic models, drafts the tree with numbered
nodes and the memo's targets, writes one MetricFlow metric per node, puts formulas on nodes that add up
from their children, states every other link as a driver, and submits it all as pending proposals in
trees/<company>/run<N>/. Its only tools are the ones defined here (see session.py for what they reach):
built-in tools are off, no settings load from the machine, and the agent never learns which company it's
on. A run stops when it passes MAX_BUDGET_USD.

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

from session import ROOT, Session, ToolError

MODEL = "claude-opus-5-5"
EFFORT = "high"
MAX_TURNS = 60
MAX_BUDGET_USD = 1.25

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


def build_tools(s: Session, calls: list) -> list:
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

    specs = [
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
    return [tool(name, desc, schema)(wrap(name, fn, blocking)) for name, desc, schema, fn, blocking in specs]


def api_key() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"]
    path = pathlib.Path(os.environ.get("INSIGHT_FACTORY_KEY_FILE", "~/.config/insight-factory/anthropic_api_key")).expanduser()
    if not path.exists():
        sys.exit(f"No API key: set ANTHROPIC_API_KEY or save one to {path}.")
    return path.read_text().strip()


async def run(company: str, run_no: int) -> dict:
    out = ROOT / "trees" / company / f"run{run_no}"
    if out.exists():
        sys.exit(f"{out} exists. Move it aside before running again.")
    if run_no not in PROMPT:
        sys.exit(f"Run {run_no} isn't built yet.")
    s, calls = Session(company, run_no, out), []
    tools = build_tools(s, calls)
    server = create_sdk_mcp_server("factory", "0.1.0", tools)
    with tempfile.TemporaryDirectory() as home:
        options = ClaudeAgentOptions(
            model=MODEL,
            effort=EFFORT,
            system_prompt=SYSTEM,
            tools=[],
            allowed_tools=[f"mcp__factory__{t.name}" for t in tools],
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
        async for msg in query(prompt=PROMPT[run_no], options=options):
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
    out.mkdir(parents=True, exist_ok=True)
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
        "budget_usd": MAX_BUDGET_USD,
        "usage": result.usage if result else None,
        "submitted": [p["id"] for p in s.submitted] if s.submitted else None,
        "agent_saw": init,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    (out / "summary.md").write_text(summary.strip() + "\n")
    (out / "transcript.json").write_text(json.dumps({"agent": transcript, "tool_calls": calls}, indent=2, ensure_ascii=False) + "\n")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("run", type=int)
    args = ap.parse_args()
    meta = asyncio.run(run(args.company, args.run))
    print(json.dumps({k: meta[k] for k in ("company", "run", "result", "turns", "seconds", "cost_usd_estimate", "submitted")}))


if __name__ == "__main__":
    main()
