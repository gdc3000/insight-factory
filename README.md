# Insight Factory

An agent that drafts a company's KPI tree from its strategy memo, tests each link against the data, and changes the
tree when the evidence changes.

**[Live demo](https://gdc3000.github.io/insight-factory/)** · [Control company](https://gdc3000.github.io/insight-factory/control/) · [Spec](SPEC.md)

https://github.com/user-attachments/assets/9151d116-9fad-45d1-a5ed-beefb091d7ae

Narration is a synthetic voice ([Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)).

Tools can already draft a metric tree, and agents can already answer one question at a time. Insight Factory keeps
the tree. Every link between two metrics is a hypothesis with its evidence attached, and each new cut of data
reopens it. People approve every change, and each decision is a git commit.

## What the demo shows

Crewbook is a fictional company that sells scheduling software to trade contractors. A generator writes its strategy
memo, two years of monthly data, and the data team's dbt models, with patterns planted where the right answer is
known. The agent runs the loop twice: run 1 sees January 2024 through June 2025, and run 2 adds the rest of 2025.

- **The trap.** The memo assumes bug reports hurt satisfaction and usage, and sets a target to cut them 30%. In
  Crewbook's data, accounts that use the product more file more bug reports and are more satisfied. The agent held
  usage fixed, found no effect on satisfaction, and named usage as the common cause. It found no effect on usage
  either, so the demo flags the bug-report target as resting on a link that isn't supported.
- **The control.** A second company shares the memo, but in its data bug reports do lower satisfaction. There the
  agent rated the same link Promising. Opposite verdicts from the same memo show the agent read the data.
- **Two jumps that need opposite answers.** In August 2025, new ARR jumps because a sync bug counts some deals
  twice. The agent called it a data issue and proposed a fix. In September 2025, the onboarding rate jumps because
  guided onboarding shipped to every new account. The agent called it a business change and left the metric alone.
- **New evidence moves the tree.** Run 2 reads an A/B test that run 1 could only plan. Onboarding's effect on usage
  rises from Promising to Strong.

## Ask the tree

An MCP server reads the same files the demo charts, so any MCP client can question the tree. Asked "How are we
doing, and what should we focus on next quarter?", Claude started both answers from the same biggest gap, churned
ARR, and flagged new ARR's double count. The answers split on bug reports:

> **Crewbook:** "9→7 and 9→8, bug reports to satisfaction or usage: both Not supported (R3, R10). Bug reports don't
> move either one."
>
> **Control:** "Promising: 10→8 (fewer bug reports raise satisfaction, R3)."

The full answers are in [`docs/answers/`](docs/answers/). The two companies number their metrics differently,
because the agent numbers each tree as it drafts it.

## How the loop works

1. **Draft.** The agent reads the strategy memo and drafts a goal tree: ARR at the top, then numbered metrics with
   the memo's targets.
2. **Map.** It writes a [MetricFlow](https://github.com/dbt-labs/metricflow) metric for each node from the data
   team's semantic models. A node with no data names the data it needs.
3. **Hypothesize.** Where a node adds up from its children, it writes the formula. Every other link becomes a
   driver with an expected sign, such as "satisfaction drives renewal."
4. **Test.** It works a queue in the order code sets: the chain of metrics that costs the goal the most comes
   first, then the weakest evidence. Each test becomes research with its method, effect size, and caveats.
5. **Update.** It writes proposals. A person approves or rejects each one with one command.

Code, not the agent, decides four things: a piece of research's evidence level from its method, who approves each
change, which jumps count as unusual, and the queue's order. The agent never sees the answer key. Its only tools read
the memo and query the metric layer. The evidence levels follow the [ESSA evidence
tiers](https://www.cde.ca.gov/re/es/evidence.asp), from Rationale for a correlation to Strong for a randomized
experiment.

## How well it works

Six checks score run 2 against the generator's answer key, with 3 repeats per company on Claude Opus 5.5.

| Check | Crewbook | Control |
| --- | --- | --- |
| Code marks the two planted jumps and nothing else | 3/3 | 3/3 |
| The agent explains each jump as data or business correctly | 3/3 | 3/3 |
| It proposes a data fix for new ARR and none for onboarding | 3/3 | 3/3 |
| Every link's evidence level matches the answer key | 1/3 | 2/3 |
| The biggest gap runs from ARR through churned ARR to renewal | 3/3 | 3/3 |
| The two companies get opposite verdicts on bug reports | 3/3 | 3/3 |

Every miss is the same link, satisfaction → renewal. In two Crewbook repeats, the agent kept run 1's inconclusive
result instead of retesting it on run 2's data, where the same analysis finds the effect. In one control repeat, it
read an inconclusive result as evidence against. [IDEAS.md](IDEAS.md) describes a fix for the first. The demo
shows one run of each company, and both pass all six checks.

At API rates, drafting a tree costs ~$0.40 and run 2's tests cost ~$1.50 per company.

## Run it

You need [Node](https://nodejs.org/) 22 or later for the demo, and [uv](https://docs.astral.sh/uv/) for the rest.

```sh
git clone https://github.com/gdc3000/insight-factory.git
cd insight-factory
make demo
```

`make demo` builds the demo for both companies from the committed trees and serves it at `http://localhost:4173`,
with the control company at `/control/`.

| To | Run | Notes |
| --- | --- | --- |
| Ask the tree from Claude Code | `uv sync`, then `claude` in the repo | `.mcp.json` registers `crewbook` and `crewbook-control` |
| Rebuild both companies from the seed | `uv run generator/build.py` | ~15 seconds |
| Rerun run 2 on both companies and score it | `uv run evals/repeat.py both --repeats 1` | Needs `ANTHROPIC_API_KEY` and the rebuilt companies; ~$3 |

## What's in the repo

| Folder | Holds |
| --- | --- |
| `generator/` | Writes both companies: the memo, the data, the DuckDB warehouse, the dbt and semantic models, and the answer key |
| `agent/` | The agent on the Claude Agent SDK, its tools, the approve command, and the code that replays the tree |
| `trees/` | Each company's proposal log, research, questions, and runs, with each phase's transcript |
| `evals/` | The five checks and the repeat runner |
| `server/` | The MCP server and its parity check against the demo |
| `web/` | The demo page: React, React Flow, and ELK for the tree's layout |
| `truth/` | The answer key, which no agent tool reaches |
| `spike/` | The early test of the trap on small versions of both companies |
| `docs/` | The two answers above, and the script that records the demo video (`make recording`) |

[`SPEC.md`](SPEC.md) holds the design, including [what the POC leaves out](SPEC.md#not-in-the-poc).

## License

[Apache-2.0](LICENSE).
