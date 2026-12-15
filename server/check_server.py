"""Check the MCP server over stdio, as a client sees it, on both companies.

    uv run server/check_server.py

Starts each server the way .mcp.json registers it, lists its tools, and calls each one. The biggest gap must run
from ARR through churned ARR to gross renewal rate, the bug reports → satisfaction driver must be not supported on
the trap company and supported on the control, and a bad argument must come back as a tool error.
"""

import asyncio
import json
import pathlib
import sys

from mcp import Client, StdioServerParameters

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = {"tree_brief", "metric", "driver_evidence"}
GAP = ["ARR", "Churned ARR", "Gross renewal rate"]


async def check(name: str, spec: dict) -> list[tuple[bool, str]]:
    params = StdioServerParameters(command=spec["command"], args=spec["args"], env=spec.get("env"), cwd=ROOT)
    out = []

    def ok(cond, text):
        out.append((bool(cond), text))

    async with Client(params) as c:
        tools = (await c.list_tools()).tools
        ok({t.name for t in tools} == TOOLS, f"tools are {', '.join(sorted(TOOLS))}")
        ok(all(t.annotations and t.annotations.read_only_hint for t in tools), "every tool is marked read-only")
        ok(c.instructions and "biggest gap" in c.instructions, "the server's instructions say to start from the biggest gap")

        async def call(tool, args=None):
            r = await c.call_tool(tool, args or {})
            return r, (None if r.is_error else json.loads(r.content[0].text))

        _, b = await call("tree_brief")
        gap = [b["goal"]["name"]] + [x["name"] for x in b["biggest_gap"]["links"]]
        ok(gap == GAP, f"biggest gap runs {' → '.join(gap)}")
        names = {}
        for d in b["drivers"]:
            names[(d["from"]["name"], d["to"]["name"])] = d
        bug = names.get(("Bug reports per account", "Product satisfaction"))
        want = "Not supported" if spec["env"]["COMPANY"] == "trap" else "supported"
        got = bug["evidence"] if bug else "missing"
        ok(bug and (got == "Not supported") == (want == "Not supported"), f"bug reports → satisfaction is {got} (want {want})")

        _, m = await call("metric", {"node": "renewal"})
        ok(m and m["name"] == "Gross renewal rate" and len(m.get("values", {})) == 24, "metric finds renewal rate by name, with 24 months")
        _, m = await call("metric", {"node": 1})
        adds = m.get("formula", {}).get("adds_up", "") if m else ""
        ok(m and m["name"] == "ARR" and adds.startswith("The parts add up through July 2025") and "node 2 (new ARR)" in adds,
           "metric 1 shows ARR's formula stops adding up after July 2025, when new ARR's data issue starts")

        r, e = await call("driver_evidence", {"driver": bug["driver"].replace("→", "->")})
        cause = [x.get("common_cause") for x in (e or {}).get("research", []) if x.get("common_cause")]
        if spec["env"]["COMPANY"] == "trap":
            ok(any("weekly active usage" in x for x in cause), f"driver_evidence {bug['driver']} names usage as the common cause")
        else:
            ok(not cause, f"driver_evidence {bug['driver']} names no common cause")

        r, _ = await call("metric", {"node": "bogus"})
        ok(r.is_error and "No node matches" in r.content[0].text, "an unknown node comes back as a tool error")
        r, _ = await call("driver_evidence", {"driver": "99→1"})
        ok(r.is_error and "No driver" in r.content[0].text, "an unknown driver comes back as a tool error")
    return out


def main() -> None:
    servers = json.loads((ROOT / ".mcp.json").read_text())["mcpServers"]
    passed = True
    for name, spec in servers.items():
        print(f"\n{name} (COMPANY={spec['env']['COMPANY']})")
        for good, text in asyncio.run(check(name, spec)):
            print(f"  {'PASS' if good else 'FAIL'} {text}")
            passed = passed and good
    print("\nPASS" if passed else "\nFAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
