# Insight Factory: spec

Draft v2, December 10, 2026.

## Outcome

A proof of concept where an agent runs the goal tree refinement loop on a fictional company. It drafts the tree, maps each KPI to data, states each link as a hypothesis, tests what the data can answer, and updates the tree with the evidence. The repo is public on GitHub.

Tools exist that draft a metric tree (Mixpanel's AI metric trees) and agents exist that test hypotheses one question at a time (Databricks Genie agent mode). Nothing found keeps the tree and retests its links as results come in. The POC proves that loop and nothing more.

## Reader

A technical leader who has seen agents build software. From the README, they see the loop work in ~5 minutes without installing anything: a live demo page and a short recording.

## Constraints

- Fictional company, fictional data.
- Each component is the simplest version that proves the loop.
- One command runs it locally. The demo page is static, so GitHub Pages hosts it.
- Metric definitions follow an open standard, so the same definitions run on any warehouse the standard supports.
- The agent never sees the answer key. Its tools reach only the strategy memo and the metric layer. The generator code, ground truth, and evals sit outside that reach.

## The loop

1. **Draft.** The agent reads the fictional company's strategy memo and drafts a goal tree: the goal, its critical success factors, then driver metrics. Each node gets a number.
2. **Map.** Each node gets a metric definition over the demo warehouse, or a "not measured" flag that names the data it needs.
3. **Hypothesize.** Each link gets a type (mechanical, causal, or associative) and a testable statement, such as "product satisfaction drives renewal rate."
4. **Test.** For a link the data can answer, the agent runs an analysis and attaches the method, effect size, confidence, and caveats. For a link it can't answer, it proposes an experiment.
5. **Update.** The agent writes proposed changes to a pending file, each with a changelog entry. One command approves or rejects each proposal, and a person approves every causal claim before it changes the tree. Each approved change is a commit that records who approved it.

The demo runs the loop twice. Run 1 sees months 1 to 18, while the planted A/B test is still running, so the agent marks that link as needing an experiment. Run 2 adds months 19 to 24 and the test's readout, and the agent retests every link and updates the tree. Run 2 is the proof: the tree changes because the evidence did.

After the loop, a person asks "How are we doing, and what should we focus on next quarter?" through an MCP client and gets an answer that cites numbered nodes.

## The tree

- Each node is a metric with a permanent number. The number is assigned once and never changes or gets reused, even when the node moves or retires, so changelog entries and MCP answers that cite it stay valid.
- A link joins two numbered nodes and is named by them, such as 7→3. A node can feed more than one parent, since a common cause like usage drives several metrics, so the tree is a directed graph drawn top-down.
- Each link has a type (mechanical, causal, or associative) and one evidence status: untested, supported, contradicted, confounded, or needs experiment.
- The YAML schema, the evals, and the tree view's legend use these terms and no others.

## The planted trap

The demo data hides a counter-intuitive pattern: customers who use the product more file more bug reports, report higher satisfaction, and renew more. A naive tree assumes bug reports lower satisfaction. The POC passes when the agent's test flags that link, names usage as the likely common cause, and an eval confirms the verdict against the generator's ground truth.

The generator also plants a mechanical link (ARR from new, expansion, and churned ARR), a true driver backed by a planted A/B test, and a confounded correlation. Each one has a known answer, so the evals score the agent instead of a person grading by eye.

A control company shares the strategy memo, but its data has no trap: bug reports lower satisfaction, and usage isn't a common cause. The evals run the loop on both companies, and the agent passes only if it reaches opposite verdicts on the bug-report link. That shows it read the data rather than a familiar story.

## Components

| Component | POC version |
| --- | --- |
| Demo company | A generator that writes a B2B SaaS company's strategy memo and ~2 years of synthetic data in two installments, with planted effects and ground truth, plus a control company without the trap |
| Warehouse | A DuckDB file |
| Metric layer | dbt-duckdb models, with MetricFlow semantic models and metrics on top |
| Tree | One YAML file of numbered nodes and named links. Each approved change is a git commit, so the history is the tree's changelog |
| Agent | The Claude Agent SDK in Python, with tools to read the memo, query metrics, run analyses, and propose tree changes |
| Evals | Score the drafted tree, the link types, and the link verdicts against ground truth, on both companies |
| Views | A static React page with React Flow: a tree view (link type, evidence status, unmeasured nodes) with a stepper through the tree's commits, and a metric view with a chart per node |
| MCP server | Answer questions through the tree, pull a metric, and explain a link's evidence |

## Not in the POC

- The initiative view, comments, and data bug reports
- A Slack bot (the MCP server covers chat clients)
- Warehouse connectors beyond DuckDB
- Auth and multiple users
- Dispatching data science agents to research questions

## Decisions

- **Agent runtime:** the Claude Agent SDK in Python. Anyone with an API key runs the loop, and the agent design is visible in the code.
- **Views:** a static React page with React Flow, built from the tree YAML and precomputed metric JSON, hosted on GitHub Pages.
- **Link tests:** transparent methods first (correlation, partial correlation, lagged regression, and the planted A/B readout), so a reader can check each verdict. DoWhy comes later for causal links.
- **Metric layer:** dbt-duckdb for models and MetricFlow (Apache-2.0 since v0.209.0) for semantic models and metrics. dbt Labs is aligning MetricFlow with the Open Semantic Interchange spec, so the definitions aren't tied to DuckDB. If its Python interface is awkward for the agent, boring-semantic-layer can be added as a query layer later.
- **License:** Apache-2.0, matching dbt and MetricFlow.

## Milestones

1. Spec approved.
2. Mockups of the tree view and the metric view, at 1280 and 390 wide.
3. The generator and warehouse, with planted effects, the control company, and ground truth.
4. Loop steps 1 to 3: draft, map, and hypothesize.
5. Loop steps 4 and 5, with the evals.
6. The views and the MCP server.
7. README with the demo, and the repo public.
