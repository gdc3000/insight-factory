"""The Insight Factory MCP server: read-only questions about one company's goal tree.

    COMPANY=trap uv run server/server.py         serve trees/trap over stdio (trap is the default)
    TREE_DIR=<folder> uv run server/server.py    serve another tree folder, such as an eval's scratch copy

Three tools: tree_brief (how the company is doing, from the biggest gap down), metric (one node: its values and what
bears on it), and driver_evidence (one driver's research). Every call replays the proposal log with agent/tree.py as
of its latest step and reads the metric values agent/export_metrics.py wrote, the files the views chart, so the server
needs no warehouse, no dbt, and no model. It returns numbered nodes and drivers, and the client writes the answer. It
writes nothing. .mcp.json at the repo root registers the trap company as crewbook and the control as crewbook-control.
"""

import json
import os
import pathlib
import re
import sys
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agent"))
import formula as F  # noqa: E402
import tree as T  # noqa: E402

COMPANY = os.environ.get("COMPANY", "trap")
TREE_DIR = pathlib.Path(os.environ.get("TREE_DIR") or ROOT / "trees" / COMPANY).resolve()

# The views' words (web/src/model/model.js): the evidence ladder in the ESSA tiers' words, pace, and initiative kinds.
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WORD = {"untested": "Untested", "observed": "Rationale", "adjusted": "Promising", "quasi-experiment": "Moderate",
        "experiment": "Strong", "against": "Not supported"}
RWORD = ["Untested", "Rationale", "Promising", "Moderate", "Strong"]
RHOW = ["No research tests it yet", "Correlation or interviews", "Holds with controls", "Natural experiment", "Randomized experiment"]
PACE_WORD = {"on": "On pace", "behind": "Behind pace", "met": "Met", "missed": "Missed"}
KIND = {"business": "Business", "data": "Data", "research": "Research"}
SCALE_UNIT = re.compile(r"^\s*\d+\s*-\s*(\d+)\s*$")
OPS = {"-": "−", "*": "×", "/": "÷", "+": "+"}


def company_name() -> str:
    memo = ROOT / "companies" / COMPANY / "memo.md"
    m = memo.exists() and re.search(r"^#\s+(.+?)\s+strategy memo", memo.read_text(), re.M)
    name = m[1] if m else "Demo company"
    return name + (" (control company)" if COMPANY == "control" else "")


def month_name(ym) -> str:
    y, m = str(ym).split("-")[:2]
    return f"{MONTHS[int(m) - 1]} {y}"


def day_name(iso) -> str:
    y, m, d = map(int, str(iso).split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"


def research_id_key(r: str) -> int:
    return int(r[1:]) if r[1:].isdigit() else 0


class Tree:
    """The tree as of its latest step, with the views' formats and words."""

    def __init__(self):
        if not (TREE_DIR / "tree" / "proposals.yaml").exists():
            raise ToolError(f"No tree at {TREE_DIR}: set COMPANY to trap or control, or TREE_DIR to a tree folder.")
        self.log = log = T.Log(TREE_DIR)
        self.S = T.State(log)
        self.metrics = T.load_export(TREE_DIR)
        approved = [p for p in log.proposals if p.get("status") == "approved"]
        dates = [str(p["decided"]) for p in approved] + [str(r["landed"]) for r in log.runs if r["run"] >= 2]
        self.date = max(dates) if dates else (str(log.runs[0]["landed"]) if log.runs else None)
        self.run = next((r for r in reversed(log.runs) if self.date and str(r["landed"]) <= self.date), None)
        if not self.run:
            raise ToolError("No run's data have landed in this tree yet.")
        self.V = T.Values.from_export(self.S, self.metrics, self.run["through"])
        self.chain = self.V.chain()
        self.chain_nodes, self.chain_drivers = self.V.on_chain()
        self.accepted_on = {c["accept_research"]["research"]: str(p["decided"])
                            for p in approved for c in p["changes"] if "accept_research" in c}
        self.answered_on = {c["answer_question"]["question"]: str(p["decided"])
                            for p in approved for c in p["changes"] if "answer_question" in c}
        self.pending = [p for p in log.proposals if p.get("status") == "pending"]
        self.pending_research = {c["accept_research"]["research"] for p in self.pending for c in p["changes"] if "accept_research" in c}
        moves = {(log.research[r]["describes"]["node"], str(log.research[r]["describes"]["month"]))
                 for r in self.pending_research if log.research.get(r, {}).get("describes")}
        self.queue = T.queue(self.V, moves)

    # ---------- Formats ----------
    def fmt_of(self, n: int) -> tuple[str, str]:
        m = self.metrics.get(self.S.nodes[n].get("metric") or "")
        return (m["format"], m["unit"] or "") if m else ("number", "")

    def fmt(self, n: int, v) -> str:
        f, _ = self.fmt_of(n)
        if v is None:
            return "no value"
        return f"${v:.1f}M" if f == "usd" else f"{v:.1f}%" if f == "pct" else f"{v:.2f}"

    def unit_text(self, n: int) -> str:
        u = self.fmt_of(n)[1]
        m = SCALE_UNIT.match(u)
        return f"of {m[1]}" if m else u

    def fmt_unit(self, n: int, v) -> str:
        u = self.unit_text(n)
        return self.fmt(n, v) + (" " + u if u else "")

    def fmt_target(self, n: int, v) -> str:
        f = self.fmt_of(n)[0]
        if f == "usd":
            return f"${v:g}M" if float(v).is_integer() else f"${v:.1f}M"
        return f"{v:g}%" if f == "pct" else f"{v:.1f}"

    def fmt_gap(self, n: int, g: float) -> str:
        f, u, a = *self.fmt_of(n), abs(g)
        if f == "usd":
            return f"${a:.2f}M" if a < 0.095 else f"${a:.1f}M"
        if f == "pct":
            return f"{a:.1f} pts"
        u = "points" if SCALE_UNIT.match(u) else u
        return f"{a:.2f}" + (" " + u if u else "")

    def fmt_change(self, n: int, d: float) -> str:
        f, a = self.fmt_of(n)[0], abs(d)
        return f"${a:.2f}M" if f == "usd" else f"{a:.1f} pts" if f == "pct" else f"{a:.2f}"

    def pace_text(self, n: int, p: dict) -> str:
        if p["after"]:
            return ("Met by " if p["status"] == "met" else "Missed by ") + self.fmt_gap(n, p["gap"])
        return self.fmt_gap(n, p["gap"]) + (" ahead of pace" if p["status"] == "on" else " behind pace")

    def lname(self, n: int) -> str:
        s = self.S.nodes[n]["name"]
        return s[0].lower() + s[1:] if re.match(r"^[A-Z][a-z]", s) else s

    def ref(self, n: int) -> dict:
        return {"node": n, "name": self.S.nodes[n]["name"]}

    def held(self, h) -> str:
        n = T.node_ref(h)
        return f"node {n} ({self.lname(n)})" if n in self.S.nodes else str(h)

    # ---------- Nodes ----------
    def latest(self, n: int) -> str | None:
        lm = self.V.last_month(n)
        return f"{self.fmt_unit(n, self.V.node(n, lm))} in {month_name(lm)}" if lm else None

    def target(self, n: int) -> dict | None:
        t = self.S.targets.get(n)
        if not t:
            return None
        down = self.S.nodes[n]["better"] == "down"
        out = {"target": ("At most " if down else "") + self.fmt_target(n, t["value"]) + " by " + month_name(t["by"]),
               "counts_from": month_name(t["from"])}
        p = self.V.pace(n)
        if p:
            out["status"] = PACE_WORD[p["status"]]
            out["gap"] = self.pace_text(n, p)
            if not p["after"]:
                out["where_pace_says_it_should_be_now"] = self.fmt_unit(n, p["pace"])
        if t.get("docs"):
            out["set_in"] = [f"{d['title']} ({d['by']})" if d.get("by") else d["title"] for d in t["docs"]]
        r = self.rests(n)
        if r:
            out["rests_on"] = r
        issue = self.data_issue(n)
        if issue:
            out["data_issue"] = issue
        return out

    def rests(self, n: int) -> dict | None:
        r = self.S.rests_on(n)
        if not r:
            return None
        path = "→".join(map(str, r["path"]))
        if not r["weakest"]:
            return {"text": f"Adds up to the goal by definition, through {path}."}
        w = r["weakest"]
        word = WORD[self.S.level(w)["key"]]
        if r["against"]:
            return {"text": f"Rests on {w}, which is not supported.", "weakest": w, "warning": True}
        return {"text": f"Rests on {path}, weakest at {w} ({word.lower()}).", "weakest": w}

    def formula_words(self, n: int) -> str:
        words = []
        for t in F.tokenize(self.S.nodes[n]["formula"]):
            if t["t"] == "node":
                k = t["n"]
                if t["lag"] == -12:
                    words.append(f"{self.S.nodes[k]['name']} a year earlier")
                elif t["lag"]:
                    words.append(f"{self.lname(k)} {-t['lag']} months earlier")
                else:
                    words.append(self.lname(k))
            elif t["t"] == "metric":
                words.append((self.metrics.get(t["name"]) or {}).get("label", t["name"]))
            elif t["t"] == "num":
                words.append(f"{t['v']:g}")
            elif t["v"] != "%":
                words.append(OPS.get(t["v"], t["v"]))
        text = " ".join(words).replace("( ", "(").replace(" )", ")")
        return f"{self.S.nodes[n]['name']} = {text}"

    def adds_up(self, p: int) -> dict | None:
        """Whether node p's formula reconciles with its metric, in the views' words."""
        x = self.S.nodes[p]
        r = self.V.reconcile(p) if x.get("formula") else None
        if not r:
            return None
        if not r["off"]:
            return {"adds_up": True, "text": f"The parts add up to {self.lname(p)} every month."}
        off, last = r["off"], r["to"]
        prev = F.shift(off, -1)
        before = 0.0
        if off > r["from"]:
            f = F.evaluate(F.parse(x["formula"]), prev, self.V.node, self.V.metric)
            before = f - self.V.metric(x["metric"], prev)
        per = (r["gaps"][last] - before) / (T.mi(last) - T.mi(off) + 1)
        text = (f"The parts add up through {month_name(prev)}, then run {self.fmt_gap(p, per)} a month "
                f"{'over' if per > 0 else 'under'} {self.lname(p)}.")
        for k in F.terms(x["formula"]):
            m = next((m for m in self.moves(k) if m["month"] == month_name(off) and m["state"] == "Data issue"), None)
            if m:
                text += f" The break starts the month node {k} ({self.lname(k)}) shows a data issue ({m['research']})."
        return {"adds_up": False, "from": month_name(off), "text": text}

    # ---------- Unusual moves ----------
    def move_view(self, mv: dict) -> dict:
        n, month = mv["node"], mv["month"]

        def describes(r):
            d = self.log.research[r].get("describes")
            return d and d["node"] == n and str(d["month"]) == month

        acc = next((r for r in self.S.current() if describes(r)), None)
        pend = next((r for r in sorted(self.pending_research, key=research_id_key) if r in self.log.research and describes(r)), None)
        fix = next((i for i, x in self.S.inits.items() if x.get("kind") == "data" and n in (x.get("fixes") or [])), None)
        if acc:
            expl = self.log.research[acc]["describes"]["explanation"]
            state = {"data": "Fixed" if fix in self.S.closed else "Data issue", "business": "Explained: the business changed"}.get(expl)
            state = state or ("Unusual jump" if mv["up"] else "Unusual drop")
        else:
            state = "Proposed" if pend else ("Unusual jump" if mv["up"] else "Unusual drop")
        bound = abs(mv["median"]) + 3 * mv["spread"]
        out = {"node": n, "name": self.S.nodes[n]["name"], "month": month_name(month), "state": state,
               "what": f"{self.S.nodes[n]['name']} {'rose' if mv['change'] >= 0 else 'fell'} {self.fmt_change(n, mv['change'])} in "
                       f"{month_name(month)}. It rarely moves more than {self.fmt_change(n, bound)} in a month."}
        r = acc or pend
        if r:
            out["finding"] = self.log.research[r]["describes"]["finding"]
            out["research"] = r + ("" if acc else " (proposed)")
        if fix and acc and self.log.research[acc]["describes"]["explanation"] == "data":
            out["fix"] = self.init_view(fix)
        return out

    def moves(self, n: int) -> list[dict]:
        return [self.move_view(mv) for mv in (self.V.moves(n) or {}).get("list", [])]

    def data_issue(self, n: int) -> str | None:
        for m in self.moves(n):
            if m["state"] == "Data issue":
                fix = m.get("fix")
                until = f" until {fix['initiative']} ({fix['name']}) is done" if fix else ""
                return f"From {m['month']}, this number counts a data error{until}: {m['finding']}"
        return None

    # ---------- Drivers and research ----------
    def level(self, d: str) -> dict:
        v = self.S.level(d)
        if v["key"] == "against":
            meaning = f"Research at the {RWORD[v['rung']].lower()} level found it doesn't hold"
        else:
            meaning = RHOW[v["rung"]]
        return {"evidence": WORD[v["key"]], "meaning": meaning}

    def research_for(self, d: str) -> list[str]:
        return [r for r in self.S.current() if any(t["driver"] == d for t in self.log.research[r].get("tests") or [])]

    def test_of(self, r: str, d: str) -> dict:
        return next(t for t in self.log.research[r]["tests"] if t["driver"] == d)

    def strongest(self, d: str) -> str | None:
        v = self.S.level(d)
        if v["key"] == "untested":
            return None
        best = None
        for r in self.research_for(d):
            t = self.test_of(r, d)
            if t["direction"] != "inconclusive" and (t["direction"] == "against") == (v["dir"] == "against"):
                if not best or T.METHOD_RUNG[self.log.research[r]["method"]] >= T.METHOD_RUNG[self.log.research[best]["method"]]:
                    best = r
        return best

    def chip(self, r: str, d: str | None) -> str:
        g = T.METHOD_RUNG[self.log.research[r]["method"]]
        if not g:
            return "Fact finding"
        t = self.test_of(r, d) if d else {}
        return RWORD[g] + {"against": ", against", "inconclusive": ", inconclusive"}.get(t.get("direction"), "")

    def delivered(self, i: str) -> bool:
        """As the views have it: closed through the log, or a research initiative that accepted research delivers."""
        if i in self.S.closed:
            return True
        return self.S.inits[i].get("kind") == "research" and any(self.log.research[r].get("delivers") == i for r in self.S.accepted)

    def planned_for(self, ids: list) -> list[str]:
        """Open research initiatives that answer any of ids (drivers or questions)."""
        return [i for i, x in self.S.inits.items() if x.get("kind") == "research" and not self.delivered(i)
                and any(a in ids for a in x.get("answers") or [])]

    def resting(self, d: str) -> list[str]:
        out = []
        for c in self.S.commitments_on(d):
            kind, k = c.split(" ", 1)
            out.append(f"the target on node {k} ({self.lname(int(k))})" if kind == "target" else f"{k} ({self.S.inits[k]['name']})")
        return out

    def about(self, x) -> list[str]:
        """Questions about x (a node or a driver), open ones first."""
        return [q["id"] for q in self.questions() if x in q["about"]]

    def driver_line(self, d: str) -> dict:
        x = self.S.drivers[d]
        out = {"driver": d, "statement": x["statement"], "from": self.ref(x["from"]), "to": self.ref(x["to"]), **self.level(d),
               "on_biggest_gap": d in self.chain_drivers}
        waits = [n for n in (x["from"], x["to"]) if not self.S.measured(n)]
        if waits:
            out["waiting_on_data"] = f"Node {waits[0]} ({self.lname(waits[0])}) isn't measured yet."
        s = self.strongest(d)
        if s:
            t = self.test_of(s, d)
            out["strongest_research"] = {"research": s, "evidence": self.chip(s, d), "finding": t["finding"]}
        planned = self.planned_for([d] + [q for q in self.about(d)])
        if planned:
            out["research_planned"] = [self.init_line(i) for i in planned]
        rest = self.resting(d)
        if rest:
            out["rests_on_it"] = rest
            if self.S.level(d)["key"] == "against":
                out["warning"] = f"Not supported, and {' and '.join(rest)} rests on it."
        return out

    def research_view(self, r: str, d: str | None) -> dict:
        R = self.log.research[r]
        a = R.get("author") or {}
        out = {"research": r, "evidence": self.chip(r, d), "method": R["method"], "how": R.get("how"),
               "by": f"The agent, run {a.get('run')}" if a.get("agent") else ", ".join(x for x in (a.get("person"), a.get("team")) if x),
               "accepted": day_name(self.accepted_on[r]) if r in self.accepted_on else "Proposed, not accepted yet"}
        if d:
            t = self.test_of(r, d)
            out.update(direction=t["direction"], effect=t.get("effect"), finding=t["finding"])
            if t.get("common_cause") is not None:
                out["common_cause"] = self.held(t["common_cause"])
        if R.get("describes"):
            x = R["describes"]
            out.update(month=month_name(x["month"]), explanation=x["explanation"], finding=x["finding"])
        out.update({k: v for k, v in {"sample": R.get("sample"), "held_fixed": [self.held(h) for h in R.get("held") or []],
                                      "caveat": R.get("caveat"), "replaces": R.get("replaces"), "delivers": R.get("delivers"),
                                      "link": f"tree/{R['link']}" if R.get("link") else None}.items() if v})
        return out

    # ---------- Initiatives and questions ----------
    def init_line(self, i: str) -> dict:
        x = self.S.inits[i]
        return {"initiative": i, "name": x["name"], "owner": x.get("owner"), "due": month_name(x["due"]) if x.get("due") else "No due date",
                "status": "Delivered" if self.delivered(i) else "Open"}

    def init_view(self, i: str) -> dict:
        x = self.S.inits[i]

        def nodes(ks):
            return ", ".join(f"{k} {self.lname(k)}" for k in ks)

        if x["kind"] == "business":
            what = "Moves " + nodes(x.get("moves") or [])
        elif x["kind"] == "data":
            what = f"Makes {nodes(x['measures'])} measurable" if x.get("measures") else "Fixes " + nodes(x.get("fixes") or [])
        else:
            what = "Answers " + " and ".join(map(str, x.get("answers") or []))
        out = {**self.init_line(i), "kind": KIND.get(x["kind"], x["kind"]), "aim": x.get("aim"), "what": what}
        if x.get("link"):
            out["link"] = x["link"]
        if x["kind"] == "business" and x.get("moves"):
            r = self.rests(x["moves"][0])
            if r:
                out["rests_on"] = r
        return out

    def questions(self) -> list[dict]:
        """The learning agenda as the views order it: open questions on the biggest gap first, then by rank and how weak
        their evidence is, then answered ones, newest first."""
        if hasattr(self, "_questions"):
            return self._questions
        queued = {q.get("node", q["id"]) for q in self.queue}
        pend_answers = {c["answer_question"]["question"] for p in self.pending for c in p["changes"] if "answer_question" in c}
        out = []
        for Q in self.log.questions:
            if str(Q["date"]) > self.date:
                continue
            q, A = Q["id"], self.S.answers.get(Q["id"])
            about = [T.node_ref(x) if T.node_ref(x) is not None else x for x in Q.get("about") or []]
            state = A["state"] if A else "open"
            waiting = any((x in self.S.nodes and not self.S.measured(x)) or
                          (x in self.S.drivers and not self.S.measured(self.S.drivers[x]["from"])) for x in about)
            planned = self.planned_for([q] + about)
            flags = []
            if q in pend_answers:
                flags.append("Answer proposed")
            if waiting:
                flags.append("Waiting on data")
            if planned:
                flags.append("Research planned")
            if state != "answered" and not waiting and any(x in queued for x in about):
                flags.append("Up next")
            if A and self.newer(q, about):
                flags.append("New research")
            v = {"question": q, "text": Q["text"], "asked_by": "The data" if Q.get("asked_by") == "data" else Q.get("asked_by"),
                 "asked": day_name(Q["date"]), "about": about,
                 "state": {"answered": "Answered", "partly": "Partly answered"}.get(state, "Open")}
            if self.S.ranks.get(q):
                v["rank"] = self.S.ranks[q]
            if flags:
                v["flags"] = flags
            if planned:
                v["research_planned"] = planned
            if A:
                g = max([T.METHOD_RUNG[self.log.research[r]["method"]] for r in A.get("cites") or []], default=0)
                v["answer"] = {"text": A.get("text"), "cites": A.get("cites") or [], "evidence": RWORD[g] if g else "Fact finding",
                               "answered": day_name(self.answered_on[q])}
            v["_chain"] = any(x in self.chain_nodes or x in self.chain_drivers or
                              (x in self.S.drivers and self.S.drivers[x]["to"] in self.chain_nodes) for x in about)
            v["_ev"] = max([self.S.level(x)["rung"] for x in about if x in self.S.drivers], default=0)
            out.append(v)
        open_ = sorted([v for v in out if v["state"] != "Answered"],
                       key=lambda v: (not v["_chain"], v.get("rank", 99), v["_ev"], research_id_key(v["question"])))
        done = sorted([v for v in out if v["state"] == "Answered"], key=lambda v: self.answered_on.get(v["question"], ""), reverse=True)
        for v in out:
            v.pop("_chain"), v.pop("_ev")
        self._questions = open_ + done
        return self._questions

    def newer(self, q: str, about: list) -> bool:
        """Research accepted after the answer changed the level of a driver the question is about."""
        at = self.answered_on.get(q)
        if not at:
            return False
        then = T.State(self.log, at)
        for d in [x for x in about if x in self.S.drivers]:
            later = any(self.accepted_on.get(r, "") > at for r in self.research_for(d))
            before = then.level(d) if d in then.drivers else None
            if later and (not before or before["key"] != self.S.level(d)["key"]):
                return True
        return False

    def queue_line(self, k: int, q: dict) -> dict:
        if q["kind"] == "move":
            mv = q["move"]
            return {"position": k, "node": q["node"], "name": self.S.nodes[q["node"]]["name"],
                    "what": f"Unusual {'jump' if mv['up'] else 'drop'} in {month_name(mv['month'])}", "on_biggest_gap": q["chain"]}
        return {"position": k, "driver": q["id"], "evidence": WORD[self.S.level(q["id"])["key"]], "on_biggest_gap": q["chain"]}

    # ---------- The biggest gap ----------
    def gap_view(self) -> dict:
        ch = self.chain
        if not ch:
            return {"text": "No biggest gap: the goal's formula has no part with a target and a value yet."}
        links = []
        for i, n in enumerate(ch["nodes"][1:]):
            parent, cost = ch["nodes"][i], ch["costs"][i]

            def costs(k):
                c = cost[k]
                if c > 0:
                    return f"Its shortfall costs {self.lname(parent)} {self.fmt_gap(parent, c)}"
                if c < 0:
                    return f"It's ahead, adding {self.fmt_gap(parent, c)} to {self.lname(parent)}"
                return f"It's exactly on pace, costing {self.lname(parent)} nothing"

            links.append({**self.ref(n), "feeds": self.ref(parent), "value": self.latest(n), "target": self.target(n),
                          "costs": costs(n),
                          "other_parts": [{**self.ref(k), "costs": costs(k)} for k in sorted(cost, key=cost.get, reverse=True) if k != n]})
        first = ch["nodes"][1]
        p = self.V.pace(first)
        text = f"Biggest gap: {self.lname(first)}, " + self.pace_text(first, p).replace("Missed by", "missed by").replace("Met by", "met by")
        last = ch["nodes"][-1]
        feeds = [d for d, x in self.S.drivers.items() if x["to"] == last]
        return {"text": text, "links": links,
                "ends_at": f"The gap stops at node {last} ({self.lname(last)}), the last node with no formula below it. "
                           f"The drivers that feed it ({', '.join(feeds) or 'none yet'}) are where its shortfall comes from, "
                           f"but code can't price a driver's gap at the goal, since that takes a forecast."}

    # ---------- The tools' answers ----------
    def brief(self) -> dict:
        S, g = self.S, self.S.goal()
        lm = self.V.last_month(g)
        year = F.shift(lm, -12) if lm else None
        growth = (self.V.node(g, lm) / self.V.node(g, year) - 1) * 100 if lm and self.V.node(g, year) else None
        targets = [n for n in S.order if n in S.targets]
        due_later = [n for n in targets if T.mi(S.targets[n]["by"]) > T.mi(self.run["through"])]
        drivers_ = [q["id"] for q in self.queue if q["kind"] == "driver"]
        drivers_ += [d for d in S.drivers if d not in drivers_]
        moves = [m for n in S.order for m in self.moves(n)]
        recon = [{**self.ref(p), **a} for p in S.order for a in [self.adds_up(p)] if a and not a["adds_up"]]
        goal_adds_up = self.adds_up(g)
        out = {
            "company": company_name(),
            "as_of": day_name(self.date),
            "data_through": month_name(self.run["through"]),
            "goal": {**self.ref(g), "value": self.latest(g),
                     "change_over_a_year": f"{growth:+.0f}% in a year" if growth is not None else None,
                     "target": self.target(g),
                     **({"formula": self.formula_words(g), "adds_up": goal_adds_up["text"]} if goal_adds_up else {})},
            "biggest_gap": self.gap_view(),
            "drivers": [self.driver_line(d) for d in drivers_],
            "targets": [{**self.ref(n), "value": self.latest(n), **self.target(n)} for n in targets],
            "targets_due_after_the_data": len(due_later),
            "data_issues": {"unusual_moves": moves, "formulas_that_stop_adding_up": recon},
            "up_next": [self.queue_line(k, q) for k, q in enumerate(self.queue, 1)],
            "open_questions": [q for q in self.questions() if q["state"] != "Answered"],
            "initiatives": [self.init_view(i) for i in sorted(S.inits, key=lambda i: (self.delivered(i), research_id_key(i)))],
            "not_measured": [{**self.ref(n), "needs": S.nodes[n].get("needs"),
                              "data_initiatives": [i for i, x in S.inits.items() if n in (x.get("measures") or [])],
                              "drivers": [d for d, x in S.drivers.items() if n in (x["from"], x["to"])]}
                             for n in S.order if not S.measured(n)],
        }
        if self.pending:
            out["proposals_waiting"] = [{"proposal": p["id"], "title": p["title"], "summary": p.get("summary"),
                                         "decider": p.get("decider")} for p in self.pending]
        return out

    def find_node(self, node) -> int:
        s = str(node).strip()
        if s.isdigit() and int(s) in self.S.nodes:
            return int(s)
        hits = [n for n in self.S.order if s and s.lower() in self.S.nodes[n]["name"].lower()]
        if len(hits) == 1:
            return hits[0]
        listing = "; ".join(f"{n} {self.S.nodes[n]['name']}" for n in (hits or self.S.order))
        raise ToolError(f"{'More than one node matches' if hits else 'No node matches'} {s!r}. Nodes: {listing}.")

    def metric(self, node) -> dict:
        S, n = self.S, self.find_node(node)
        x = S.nodes[n]
        out = {**self.ref(n), "goal": bool(x.get("goal")), "definition": x.get("definition"), "owner": x.get("owner"),
               "grain": x.get("grain"), "better": "Higher is better" if x["better"] == "up" else "Lower is better"}
        m = self.metrics.get(x.get("metric") or "")
        if not m:
            out["measured"] = False
            out["needs"] = x.get("needs")
            out["data_initiatives"] = [self.init_view(i) for i, y in S.inits.items() if n in (y.get("measures") or [])]
        else:
            lm = self.V.last_month(n)
            f = {"usd": "$M", "pct": "percent"}.get(m["format"], self.unit_text(n) or "number")
            out["metric"] = {"label": m["label"], "values_in": f, "unit": self.unit_text(n) or None, "grain": m["grain"]}
            out["value"] = self.latest(n)
            out["values"] = {k: round(v, 4) for k, v in sorted(m["values"].items()) if v is not None and lm and k <= lm}
        if n in S.targets:
            out["target"] = self.target(n)
        if n in self.chain_nodes:
            k = self.chain["nodes"].index(n)
            out["on_biggest_gap"] = f"Link {k} of the biggest gap ({' → '.join(map(str, self.chain['nodes']))})" if k else \
                "The goal, where the biggest gap starts"
        if x.get("formula"):
            out["formula"] = {"in_words": self.formula_words(n), "parts": [self.ref(k) for k in F.terms(x["formula"])]}
            a = self.adds_up(n)
            if a:
                out["formula"]["adds_up"] = a["text"]
        parents = [p for c, p in S.formula_links() if c == n]
        if parents:
            out["part_of"] = [self.ref(p) for p in parents]
        if m:
            out["unusual_moves"] = "Too little history to flag." if self.V.quarterly(n) else self.moves(n)
        out["drivers_in"] = [self.driver_line(d) for d, y in S.drivers.items() if y["to"] == n]
        out["drivers_out"] = [self.driver_line(d) for d, y in S.drivers.items() if y["from"] == n]
        fact = [r for r in S.current() if (self.log.research[r].get("describes") or {}).get("node") == n]
        if fact:
            out["fact_finding"] = [self.research_view(r, None) for r in fact]
        inits = [i for i, y in S.inits.items() if n in [T.node_ref(k) for key in ("moves", "measures", "fixes") for k in y.get(key) or []]]
        if inits:
            out["initiatives"] = [self.init_view(i) for i in inits]
        qs = [q for q in self.questions() if n in q["about"]]
        if qs:
            out["questions"] = qs
        return out

    def find_driver(self, driver) -> str:
        m = re.fullmatch(r"\s*(\d+)\s*(?:→|->|-+>?|>|to)\s*(\d+)\s*", str(driver))
        d = f"{m[1]}→{m[2]}" if m else None
        if d in self.S.drivers:
            return d
        raise ToolError(f"No driver {driver!r} in the tree. Drivers: {', '.join(self.S.drivers)}.")

    def driver(self, driver) -> dict:
        S, d = self.S, self.find_driver(driver)
        x = S.drivers[d]
        current = self.research_for(d)
        out = {"driver": d, "statement": x["statement"], "expected_sign": {"+": "positive", "-": "negative"}[x["sign"]],
               "from": {**self.ref(x["from"]), "value": self.latest(x["from"])}, "to": {**self.ref(x["to"]), "value": self.latest(x["to"])},
               **self.level(d), "pieces_of_research": len(current), "on_biggest_gap": d in self.chain_drivers}
        pos = next((k for k, q in enumerate(self.queue, 1) if q["id"] == d), None)
        out["up_next"] = f"Position {pos} of {len(self.queue)} in the agent's queue" if pos else "Not in the agent's queue"
        if any(not S.measured(n) for n in (x["from"], x["to"])):
            out["waiting_on_data"] = self.driver_line(d)["waiting_on_data"]
        out["research"] = [self.research_view(r, d) for r in sorted(current, key=lambda r: -T.METHOD_RUNG[self.log.research[r]["method"]])]
        replaced = [r for r in S.accepted if r not in S.current() and any(t["driver"] == d for t in self.log.research[r].get("tests") or [])]
        if replaced:
            out["replaced_research"] = [{"research": r, "evidence": self.chip(r, d), "finding": self.test_of(r, d)["finding"],
                                         "replaced_by": next(k for k in S.accepted if self.log.research[k].get("replaces") == r)} for r in replaced]
        pending = [r for r in sorted(self.pending_research, key=research_id_key)
                   if any(t["driver"] == d for t in self.log.research.get(r, {}).get("tests") or [])]
        if pending:
            out["research_waiting_for_review"] = [self.research_view(r, d) for r in pending]
        qs = self.about(d)
        planned = [i for i, y in S.inits.items() if y.get("kind") == "research" and any(a in [d] + qs for a in y.get("answers") or [])]
        if planned:
            out["research_initiatives"] = [self.init_view(i) for i in planned]
        if qs:
            out["questions"] = [q for q in self.questions() if q["question"] in qs]
        rest = self.resting(d)
        if rest:
            out["rests_on_it"] = rest
            if S.level(d)["key"] == "against":
                out["warning"] = f"Not supported, and {' and '.join(rest)} rests on it."
        return out


def dumps(x: dict) -> str:
    return json.dumps(x, ensure_ascii=False)


def when() -> str:
    """The tree's latest step and data cut, for the instructions. An empty or missing tree gets a general line."""
    try:
        t = Tree()
        return (f"The tree's latest step is {day_name(t.date)}, with data through {month_name(t.run['through'])}. Answer as of "
                f"that date, whatever today's calendar date is: now, this year, and next quarter all count from it.")
    except ToolError:
        return "The tree holds no data yet."


INSTRUCTIONS = f"""{company_name()}'s goal tree: the goal, the nodes that add up to it or drive it, each node's metric and target, the research on each driver, and the company's initiatives and open questions. Code computes every number and order these tools return. Nodes, drivers, research, questions, and initiatives keep the numbers the company's tree gives them. {when()}

How to answer
- For how the company is doing or what to focus on, call tree_brief first. Open with the goal against its target. Then walk the biggest gap link by link: the part whose shortfall costs the goal most, then the part that costs that node most. Then the evidence on the drivers that feed the gap, then what's planned, then any target or initiative that rests on a driver that's not supported.
- Cite every node by number and name, such as node 4 (churned ARR), every driver by its numbers, such as 7→6, and research, questions, and initiatives by id, such as R6, Q3, or I8.
- Use the evidence words as the tools give them: Strong, Moderate, Promising, Rationale, Untested, and Not supported. Not supported means research found the link doesn't hold. Untested means nobody has tested it.
- A pace gap says where the target said the company should be by now. Never project where a node will land, and never put a value at the goal on moving a driver: code can't price that without a forecast.
- An unusual move marked Data issue is a wrong number, not good or bad news. Say which numbers it affects before drawing anything from them.
- Speak to an executive, in plain words. metric and driver_evidence give the detail one level down: methods, effects, caveats, and monthly values."""

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
server = MCPServer(name=f"insight-factory-{COMPANY}", title=company_name(), instructions=INSTRUCTIONS, version="0.1.0",
                   log_level="WARNING")


@server.tool(annotations=READ_ONLY, structured_output=False)
def tree_brief() -> str:
    """How the company is doing and what to focus on, in the order an answer should take: the goal against its target,
    the biggest gap link by link, every driver's evidence (the ones that feed the gap first), each target's pace and
    what it rests on, data issues, what the agent tests next, open questions, initiatives, and nodes still waiting on
    data. Call it first for any question about how the business is doing."""
    return dumps(Tree().brief())


@server.tool(annotations=READ_ONLY, structured_output=False)
def metric(node: int | str) -> str:
    """One node of the goal tree: its business definition and owner, its monthly values through the latest data, its
    target and pace, its unusual moves and what explained them, its formula and whether the parts add up, the drivers
    into and out of it, and its initiatives and questions. node is a node number, such as 4, or part of its name, such
    as renewal."""
    return dumps(Tree().metric(node))


@server.tool(annotations=READ_ONLY, structured_output=False)
def driver_evidence(driver: str) -> str:
    """One driver, a testable claim that one node moves another, named by its nodes, such as 7→6 (7->6 works too):
    its evidence level, each piece of research on it (method, effect, finding, caveat, and what it held fixed),
    research planned or waiting for review, the questions about it, and the targets and initiatives that rest on it."""
    return dumps(Tree().driver(driver))


if __name__ == "__main__":
    server.run("stdio")
