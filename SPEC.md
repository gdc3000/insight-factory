# Insight Factory: spec

Draft v4, December 11, 2026.

## Outcome

A proof of concept where an agent runs the goal tree refinement loop on a fictional company. It drafts the tree, maps each KPI to data, states each link as a hypothesis, tests what the data can answer, and updates the tree with the evidence. The repo is public on GitHub.

Tools exist that draft a metric tree (Mixpanel's AI metric trees) and agents exist that test hypotheses one question at a time (Databricks Genie agent mode). Nothing found keeps the tree and retests its links as results come in. The POC proves that loop and nothing more.

## Reader

- The views serve an executive. They show how the business is doing against its targets, what drives it and how sure the company is, what's being done about it, and what needs a decision. The views speak plain language, with no repo, commit, or method terms on the surface. Definitions, methods, and sources sit one click down.
- The README serves a technical leader who has seen agents build software. From it, they see the loop work in ~5 minutes without installing anything: a live demo page and a short recording.

## Constraints

- Fictional company, fictional data.
- Each component is the simplest version that proves the loop.
- One command runs it locally. The demo page is static, so GitHub Pages hosts it.
- Metric definitions follow an open standard, so the same definitions run on any warehouse the standard supports.
- The agent never sees the answer key. Its tools reach only the strategy memo and the metric layer. The generator code, ground truth, and evals sit outside that reach.

## The loop

1. **Draft.** The agent reads the fictional company's strategy memo and drafts a goal tree: the goal, its critical success factors, then driver metrics. Each node gets a number, and nodes the memo sets targets for get them.
2. **Map.** Each node gets a business definition (one sentence, an owner, and a grain) and a metric definition over the demo warehouse, or a "not measured" flag that names the data it needs.
3. **Hypothesize.** Each link is mechanical or a driver. The agent derives mechanical links from the metric definitions and states each driver link as a testable statement, such as "product satisfaction drives renewal rate."
4. **Test.** For a driver link the data can answer, the agent runs an analysis and attaches it as a source with its method, rung, direction, effect size, confidence, and caveats. For a link it can't answer, it proposes an experiment. A person can attach an outside source, such as a research doc or an experiment readout, by link.
5. **Update.** The agent writes proposed changes to a pending file, each with a changelog entry. One command approves or rejects each proposal and shows the lane and approver it needs, and a person approves every change to a link's level before it changes the tree. Each approved change is a commit that records who approved it.

The demo runs the loop twice. Run 1 sees months 1 to 18, while the planted A/B test is still running, so the agent proposes an experiment for that link. Run 2 adds months 19 to 24 and the test's readout, and the agent retests every link and updates the tree. Run 2 is the proof: the tree changes because the evidence did.

After the loop, a person asks "How are we doing, and what should we focus on next quarter?" through an MCP client and gets an answer that cites numbered nodes.

## The tree

- Each node is a metric with a permanent number. The number is assigned once and never changes or gets reused, even when the node moves or retires, so changelog entries and MCP answers that cite it stay valid.
- The goal is node 1, with a target. The strategy memo holds the reasoning behind it.
- A node can carry a target: a value, a period, and who agreed to it. Targets on nodes joined by mechanical links must add up, and the views show any gap between the children's targets and the parent's.
- A target on a driver shows the level of the link it rests on, and the views flag one that rests on a link at against.
- A node that isn't measured names the data it needs and links to the initiative that will collect it. Until the data arrives, its links hold only document sources, and its target is the date the data arrives.
- A link joins two numbered nodes and is named by them, such as 7→3. A node can feed more than one parent, since a common cause like usage drives several metrics, so the tree is a directed graph drawn top-down.
- A mechanical link follows from the metric definitions and either reconciles or breaks.
- A driver link collects sources. Each source sits on one rung of the evidence ladder: observed, adjusted, quasi-experiment, or experiment. A link's level is its highest rung with a source for it, or against when a source against it sits on that rung or higher. A link with no sources is untested.
- Each source reports its own effect size, which never changes the level.
- A node can list initiatives: a name, an owner, a status, and a link to the system that holds the plan, such as Aha! or a Google Doc. An initiative either moves a node, and names the link it rests on so the views warn when that link turns against it, or makes a node measurable.
- The YAML schema and the evals use these terms and no others. The views show them in plain words: weak, moderate, strong, and very strong for the four rungs, not supported for against, and by definition for mechanical. Tree review shows as the leadership review.

## How the tree changes

Evidence isn't voted on; commitments are. The goal, the nodes, their business definitions, their targets, and the links that initiatives and targets rest on are commitments. Everything else is evidence.

- Questions live in `questions.yaml`, each with a permanent Q-number. Anyone adds one, leadership ranks them, and the agent tests links in order of the open questions that touch them, the initiatives and targets that rest on them, and how weak their evidence is.
- Every change is a proposal. Code assigns its lane from what it changes; the agent doesn't choose.
- **Tree review** (leadership, batched to a monthly review): a change to the goal or a node one level below it, a target on either, adding or retiring a node unless the parent node's owner takes ownership, a change to a business definition, and any change that weakens a link an initiative or target rests on.
- **Owner review** (the owner of the node the change affects, or for a link or target, the node it feeds): everything else, including new hypotheses, new sources, level changes, other targets, and technical definitions that still reconcile.
- Evidence never changes a commitment. When evidence undercuts one, the agent opens a tree review proposal. It does the same when a node is still unmeasured at a review, and it raises a question when a node misses its target two reviews running.
- A link at against stays in the tree, so nobody proposes it again without new evidence.
- Each tree review tags the tree in git.

## The planted trap

The demo data hides a counter-intuitive pattern: customers who use the product more file more bug reports, report higher satisfaction, and renew more. A naive tree assumes bug reports lower satisfaction. The POC passes when the agent's adjusted analysis puts that link at against, names usage as the likely common cause, and an eval confirms the verdict against the generator's ground truth. The memo also sets a naive target, cutting bug reports 30%, so the views must flag that target once 7→6 turns against.

The generator also plants a mechanical link (ARR from new, expansion, and churned ARR), a true driver backed by a planted A/B test, and a confounded correlation. Each one has a known answer, so the evals score the agent instead of a person grading by eye.

A control company shares the strategy memo, but its data has no trap: bug reports lower satisfaction, and usage isn't a common cause. The evals run the loop on both companies, and the agent passes only if it reaches opposite verdicts on the bug-report link. That shows it read the data rather than a familiar story.

## Components

| Component | POC version |
| --- | --- |
| Demo company | A generator that writes a B2B SaaS company's strategy memo and ~2 years of synthetic data in two installments, with planted effects and ground truth, plus a control company without the trap |
| Warehouse | A DuckDB file |
| Metric layer | dbt-duckdb models, with MetricFlow semantic models and metrics on top |
| Tree | One YAML file of numbered nodes, named links, targets, and initiatives, plus `questions.yaml` and a pending file of proposals. Each approved change is a git commit, so the history is the tree's changelog |
| Agent | The Claude Agent SDK in Python, with tools to read the memo, query metrics, run analyses, and propose tree changes |
| Evals | Score the drafted tree, the link kinds, and each driver link's level against ground truth, on both companies |
| Views | A static React page with React Flow: a tree view (evidence strength per link, metrics with no data yet, a definition on hover) with an "as of" picker over the tree's dated updates, a metric view with a chart and business definition per node, a page per metric with its definitions, target, links' sources, initiatives, and questions, and an evidence panel that lists every link by how sure the company is, with its strongest source |
| MCP server | Answer questions through the tree, pull a metric, and explain a link's evidence |

## Not in the POC

- Initiative planning or status sync (the tree only links out), comments, and data bug reports
- Forecasting what a driver's target buys at the goal, since overlapping links make summed effects count twice
- An agenda export for the tree review, a form for adding questions, and roles
- A Slack bot (the MCP server covers chat clients)
- Warehouse connectors beyond DuckDB
- Auth and multiple users
- Dispatching data science agents to research questions

## Decisions

- **Agent runtime:** the Claude Agent SDK in Python. Anyone with an API key runs the loop, and the agent design is visible in the code.
- **Views:** a static React page with React Flow, built from the tree YAML and precomputed metric JSON, hosted on GitHub Pages.
- **Link tests:** transparent methods first (correlation, partial correlation, lagged regression, and the planted A/B readout), so a reader can check each source. DoWhy comes later, for sources on the quasi-experiment rung.
- **Metric layer:** dbt-duckdb for models and MetricFlow (Apache-2.0 since v0.209.0) for semantic models and metrics. dbt Labs is aligning MetricFlow with the Open Semantic Interchange spec, so the definitions aren't tied to DuckDB. If its Python interface is awkward for the agent, boring-semantic-layer can be added as a query layer later.
- **License:** Apache-2.0, matching dbt and MetricFlow.

## Milestones

1. Spec approved.
2. Mockups of the tree view, the metric view, and the metric page, at 1280 and 390 wide.
3. The views on a fixture: a hand-written tree, questions, pending file, and metric JSON in the schemas the agent writes, served as the demo page. Alongside, a spike runs the agent on 7→6 for small versions of both companies, to test the trap early.
4. The generator and warehouse, with planted effects, the control company, and ground truth.
5. Loop steps 1 to 3: draft, map, and hypothesize.
6. Loop steps 4 and 5, with the evals. The views switch from the fixture to the agent's output.
7. The MCP server.
8. README with the demo, and the repo public once the loop runs on both companies.
