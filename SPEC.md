# Insight Factory: spec

Draft v7, December 12, 2026.

## Outcome

A proof of concept where an agent runs the goal tree refinement loop on a fictional company. It drafts the tree, maps each KPI to data, states each link as a hypothesis, tests what the data can answer, and updates the tree with the evidence. The repo is public on GitHub.

Tools exist that draft a metric tree (Mixpanel's AI metric trees) and agents exist that test hypotheses one question at a time (Databricks Genie agent mode). Nothing found keeps the tree and retests its links as results come in. The POC proves that loop and nothing more.

## Reader

- The views serve an executive. They show how the business is doing against its targets, what drives it and how sure the company is, and what's being done about it. The views speak plain language, with no repo, commit, or method terms on the surface. Definitions, methods, and research sit one click down.
- The README serves a technical leader who has seen agents build software. From it, they see the loop work in ~5 minutes without installing anything: a live demo page and a short recording.

## Constraints

- Fictional company, fictional data. The company is Crewbook, which sells scheduling and job tracking software to trade contractors.
- Each component is the simplest version that proves the loop.
- One command runs it locally. The demo page is static, so GitHub Pages hosts it.
- Metric definitions follow an open standard, so the same definitions run on any warehouse the standard supports.
- The agent never sees the answer key. Its tools reach only the strategy memo and the metric layer. The generator code, ground truth, and evals sit outside that reach.

## The loop

1. **Draft.** The agent reads the fictional company's strategy memo and drafts a goal tree: the goal, its critical success factors, then driver metrics. Each node gets a number, and nodes the memo sets targets for get them.
2. **Map.** Each node gets a business definition (one sentence, an owner, and a grain) and a MetricFlow metric built from the demo company's semantic models. A node with no measure to build from stays not measured and names the data it needs.
3. **Hypothesize.** Where a node adds up from its children, the agent writes the formula on the parent node, and the by-definition links follow from it. The agent states every other link as a driver: a testable statement with an expected sign, such as "product satisfaction drives renewal rate."
4. **Test.** The agent works its queue in the order code sets (see Pace and unusual moves). For an unusual move, it writes research that describes the node and says whether the data or the business changed. For a driver the data can answer, the agent runs an analysis and writes it as research, with its method, direction, effect size, and caveats. Code sets its rung from the method. For a driver the data can't answer, the agent proposes a research initiative, such as an experiment, for the team that would run it. A person can attach outside research, such as a research doc or an experiment readout, by link.
5. **Update.** The agent writes proposals to the log, each a set of changes with a plain-language summary. One command approves or rejects each proposal and shows the lane and decider it needs, and a person accepts every piece of research before it changes a driver's level. Each decision is a commit that records who decided.

The demo runs the loop twice. Run 1 sees months 1 to 18, while the planted A/B test is still running, so the agent proposes a research initiative to read the test's results. Run 2 adds months 19 to 24, the test's readout, and two unusual moves. The agent explains the moves, retests every driver, and updates the tree. Run 2 is the proof: the tree changes because the evidence did.

After the loop, a person asks "How are we doing, and what should we focus on next quarter?" through an MCP client and gets an answer that starts from the biggest gap and cites numbered nodes and drivers.

## The tree

- Each node is a business quantity with a permanent number, and its metric is the current way to measure it. The number is assigned once and never changes or gets reused, even when the node moves or retires, so changelog entries and MCP answers that cite it stay valid.
- The goal is node 1, ARR, with a target. The strategy memo holds the reasoning behind it.
- A node can carry targets: a round-number target for each date, the month it counts from, links to the docs that set it, and who agreed to it. Targets on nodes joined by a formula must add up, and the views show any gap between the children's targets and the parent's.
- A target below the goal shows the weakest driver on its path to the goal, and the views flag one that rests on a driver at against.
- A node can exist before its metric. A node that isn't measured names the data it needs, and a data initiative makes it measurable. Until the data arrives, its drivers hold only outside research.
- A driver joins two numbered nodes and is named by them, such as 7→6. A node can feed more than one parent, since a common cause like usage drives several metrics, so the tree is a directed graph drawn top-down.
- A by-definition link follows from the parent node's formula, which either reconciles with the metrics or breaks.
- A driver collects research. Each piece of research sits on one rung of the evidence ladder: observed, adjusted, quasi-experiment, or experiment. A driver's level is its highest rung with research for it, or against when research against it sits on that rung or higher. Inconclusive research doesn't change the level. A driver with no research is untested.
- Each piece of research reports its own effect size, which never changes the level.
- Initiatives are the company's plans, in three kinds. A business initiative moves nodes, a data initiative makes nodes measurable or fixes their data, and a research initiative answers questions. Each has an owner, an optional due date, and an optional link to the system that holds the plan, such as Aha! or a Google Doc. The views warn when a driver on a business initiative's path to the goal turns against.
- The YAML schema and the evals use these terms and no others. The views show the four rungs in the words of the ESSA evidence tiers: rationale, promising, moderate, and strong. They show against as not supported and a formula's links as by definition. Tree review shows as the leadership review, and the ranked questions show as the learning agenda. They show the constraint chain as the biggest gap, an unusual move as an unusual jump or drop, and research that describes a node as fact finding.

## How the tree changes

Evidence isn't voted on; commitments are. The goal, the nodes, their business definitions, their targets, the initiatives, and the drivers that targets and initiatives rest on are commitments. Everything else is evidence.

- Questions form the learning agenda, each with a permanent Q-number. Anyone adds one, code raises some from the data, and leadership ranks them. Code orders the agent's queue (see The agent's queue).
- Every change is a proposal. Code assigns its lane from what it changes; the agent doesn't choose.
- **Tree review** (leadership, batched to a monthly review): a change to the goal or a node one level below it, a target on either, adding or retiring a node unless the parent node's owner takes ownership, a change to a business definition or an owner, ranking questions, and any change that weakens a driver a target or initiative rests on.
- **Owner review** (the owner of the node the change affects; for a driver, the node it feeds; for a target, every node its node feeds): everything else, including new drivers, new research, answers, initiatives, other targets, and metrics that still reconcile.
- Evidence never changes a commitment. When evidence undercuts one, the agent opens a tree review proposal. It does the same when a node is still unmeasured at a review.
- A driver at against stays in the tree, and a rejected proposal stays in the log, so nobody proposes either again without new research.
- Each tree review tags the tree in git.

## Pace and unusual moves

The views show two things about how the numbers move, and both feed the loop: where a target stands before its date, and a node that moved more than usual. Slow drift on a node without a target, segment drill-downs, and a forecast of where a target lands stay out.

### Pace

- A target counts from a month, stored with it. Its pace line runs straight from the node's value in that month to the target at its date.
- Before the date, a target is on pace when the node's latest value is at or ahead of its pace line, and behind pace otherwise. After the date, it's met or missed.
- The pace line predicts nothing. It shows where the target says the company should be by now, so nobody reads it as a new commitment. The views show the gap in the node's units, such as "1.2 pts behind pace," and never a projected end value.
- When a node is behind pace at two data cuts running, code raises a question. A target missed at its date counts as behind.

### Unusual moves

- Code marks an unusual move when a node's change in one month sits more than three times the usual spread from the median change of all earlier months. The spread is the median absolute deviation (MAD), scaled to match a standard deviation, so one past spike can't hide the next. The rule needs 12 earlier changes and checks complete periods only.
- A steady trend makes steady changes, so growth alone never marks a move, and a step marks once, in the month it happens.
- A TTM node runs the rule on the monthly measure it sums, since a trailing sum spreads a step across 12 months. The move shows on the TTM node, at the month the step happened.
- A node with fewer than 12 changes, such as a quarterly survey in the two-year demo, has no moves marked. Its details say "Too little history to flag."
- When a run's data lands, code raises a question for each unusual move before the agent starts, and the question shows as asked by the data. A node has at most one open question about a move, so a later move on it shows on the chart and raises no new question.
- The agent explains a move as research that describes the node (see Records). A data explanation leads it to propose a data initiative or a metric fix. A business explanation with a suspected cause leads it to propose a driver to test.
- Nobody dismisses the question. An answer closes it, and a node's owner who knows the cause answers with research attached by link.
- In the views, an unexplained move shows as **Unusual jump** or **Unusual drop** in a neutral color whichever direction is better, since a data break often looks like good news. The badge reads **Proposed** while the agent's research is pending. A data explanation turns it to **Data issue** until a data initiative fixes the node, a business explanation clears it, and an unexplained one keeps it.

### The constraint chain

Code finds the constraint on the goal by arithmetic, through the formulas:

1. Starting at the goal, for each node in the parent's formula, code replaces the node's latest value with its pace value and recomputes the goal. The difference is what that node's shortfall costs the goal.
2. The node that costs the most is the next link in the chain, and code repeats step 1 at that node.
3. The chain stops at the last node with no formula below it.

- A node with no target has no pace line, so it can't join the chain. When the goal is ahead of pace, the chain follows the node with the smallest margin.
- The chain stops at the formulas because pricing a driver's gap at the goal needs the driver's effect size, which is the forecasting the POC leaves out.
- A driver is on the chain when it feeds a chain node, directly or through other drivers.

### The agent's queue

Code orders the agent's queue of nodes and drivers by three keys: on the chain first, then the rank leadership gave the open questions that touch it, then how weak its evidence is. Unranked questions sort after ranked ones. Two rules come before the keys. An unexplained move on the chain goes first, since a data break there can make the wrong node look like the constraint. A move off the chain goes ahead of any driver test that uses its node. The learning agenda shows the same order.

## Data model

The model stores only what nobody can compute, in three layers:

- **The proposal log** (`tree/proposals.yaml`) holds every change anyone decides, in order. It's the only copy of the tree.
- **Records written once** hold what happened: research, questions as asked, and runs. Nobody edits one, and a rerun is new research that replaces the old.
- **Everything else is computed** when the build, the agent's tools, or the MCP server replay the log: the tree at any date, levels, rungs, flags, pace, unusual moves, the constraint chain, add-up gaps, and what each target and initiative rests on.

Three things sit outside the layers: technical definitions in the metric layer, metric values from the warehouse, and ground truth with the generator.

### Records

| Record | Id | Written | Holds | Computed |
| --- | --- | --- | --- | --- |
| Node | `8` | Through the log | Name; business definition (one sentence, owner, and grain); which direction is better; a metric name or the data it needs; a formula over its children, if it adds up from them | Values; state (not defined yet, waiting on data, or measured); target status; unusual moves |
| Driver | `7→6` | Through the log | Statement; expected sign | Level; strongest research; what rests on it |
| Target | Node and date | Through the log | Value; the month it counts from; links to the docs that set it | On pace, behind pace, met, or missed, and the gap; add-up gap; what it rests on; who agreed |
| Initiative | `I3` | Through the log | Name; one-sentence aim; kind; owner; due date; outside link; what it moves, makes measurable, fixes, or answers | What it rests on; delivered |
| Research | `R6` | Once, then accepted through the log | Method; author (the agent and run, or a person); date; sample; what it held fixed; a link to the analysis or doc; the questions it was done for; the initiative it delivers; the research it replaces; a caveat; and either, for each driver it tests, a direction (for, against, or inconclusive), an effect, a one-sentence finding, and the common cause, if something it held fixed drives both ends of the driver, or, for the one node it describes, the month the move began, an explanation (data, business, or unexplained), and a one-sentence finding | Rung, for research that tests drivers |
| Question | `Q5` | Once; rank and answer through the log | Text; who asked (a person, or the data); date; what it's about (nodes, drivers, or initiatives); an answer (partly answered or answered, its text, and the research it cites) | Flags; evidence strength |
| Proposal | `P9` | The log itself | Changes; origin (a run, a question, or a person); a title and summary; date proposed; status (pending, approved, or rejected); who decided, when, and a note | Lane |
| Run | `run 2` | Once | Company date; last month of data | None |

- Code assigns every id when a record is proposed or written, and never reuses one, even when its proposal is rejected.
- Each link between records is stored once, on the record written later, and the views compute the reverse.
- Research either tests drivers or describes one node. Research that describes a node is fact finding: it sits on no rung and never changes a driver's level.
- Research names what it held fixed by node number, or by a plain name for a variable that isn't a node, such as account size.
- A test names its common cause from what the research held fixed, so the evals read it from the record instead of the finding's wording.
- A question can name a driver the tree doesn't have yet, but not a missing node. The agent proposes the node first, since a node can exist before its metric.
- An initiative's kind sets what it must name. A business initiative names the nodes it moves, a data initiative names the nodes it makes measurable or fixes, and a research initiative names the questions or drivers it answers.

### Changes

A proposal is a set of changes with one decider. Code splits a run's changes by decider and computes the lane when the proposal is decided, from the tree as it stands then.

| Change | Decider |
| --- | --- |
| Add a node | Leadership, unless the parent node's owner takes ownership |
| Change a node | The node's owner for a metric that still reconciles. Leadership for any other change |
| Retire a node | Same as adding a node |
| Add a driver | The owner of the node it feeds |
| Accept research | The owner of each node its drivers feed, or of the node it describes. Leadership when it weakens a driver that a target or initiative rests on |
| Set or clear a target | Leadership on the goal or a node one level below it. Otherwise the owners of the nodes its node feeds |
| Add, change, or close an initiative (**Plan research** for the research kind) | The owner of the node it touches. Leadership for the goal or a node one level below it |
| Answer a question | The decider of the research it cites |
| Rank questions | Leadership |

- The approve command stamps the company's date, and git keeps the real one. For the evals, it approves every proposal, so the score measures the agent alone.
- A rejected proposal stays in the log, and the agent doesn't propose it again without new research.
- The views show a pending proposal as **Proposed** on the thing it touches.

### What code computes

- **Rung:** code sets it from the method, using the table below.
- **What a target or initiative rests on:** the path from its node to the goal, flagged at its weakest driver.
- **The agent's queue:** the order in The agent's queue, as a function the agent's tools call. The views show it as **Up next**, and the learning agenda follows it.
- **Add-up check:** for each date where every node in a parent's formula has a target, the formula applied to the children's targets, compared with the parent's target.
- **Question flags:** waiting on data when a node it's about has no metric, research planned when a research initiative answers it, up next when the queue reaches one of its drivers or nodes, and new research when research accepted after its answer changes the level of a driver it's about. A question's evidence strength is the strongest research its answer cites. When an answer cites only research that describes a node, its strength is fact finding.
- **Delivered:** a data initiative when its node gets a metric, and a research initiative when research that cites it is accepted. Any initiative can also close through the log.
- **Pace, unusual moves, and the constraint chain:** the rules in Pace and unusual moves, at each data cut.
- **Reconciliation:** for each formula, the month its nodes' metrics stop adding up, if they do. It sets the lane for a node change, and the views don't show it.

| Method | Rung |
| --- | --- |
| Correlation; interviews or open-ended survey answers | Observed |
| Comparison within groups; partial correlation; regression with controls, including lagged and fixed-effects models | Adjusted |
| Difference in differences; regression discontinuity | Quasi-experiment |
| Randomized experiment | Experiment |
| Description of one node's series: when it moved, how much, and what lined up with it | None (fact finding) |

### Metric layer and ground truth

- The generator ships the data team's layer: the warehouse, dbt models, and semantic models. The agent writes one MetricFlow metric per node from them, and a node with no measure to build from isn't measured.
- A target's value follows its metric's grain, and a metric's window matches how the memo states the number: a figure for a year, such as last year's renewal rate, is a trailing 12 months, while a figure for a month, a signup cohort, or a quarter keeps that grain. Nodes joined by a formula share a window, so the formula reconciles.
- Approving a change to a node's metric writes the metric file. The build replays the log and fails if a file differs.
- Metric values use the current definition, so a definition change restates history, and the charts mark the date of the change.
- Ground truth is keyed by the generator's measure names, since the agent assigns node numbers. The evals reach it through each node's metric.

### As of

- The picker steps through each date with an approved proposal, grouped by run and labeled with the run's data cut. Leadership reviews show as marked steps. Each run after the first also gets a step when its data lands, before any decision in that run, so the views show unusual moves before the agent explains them.
- At each step, the views show the tree as of that date, the charts with data through the latest run then, and the proposals still pending then. Pace, unusual moves, and the constraint chain come from the values the charts show at that step, so a move appears only from the run whose data holds it.

### Files

| Path | Holds |
| --- | --- |
| `tree/proposals.yaml` | The proposal log |
| `tree/research/R6/` | A research record, with the agent's query and output |
| `tree/questions.yaml` | Questions as asked |
| `tree/runs.yaml` | Runs |
| `metrics/<name>.json` | A metric's values on the latest run's data, for the views and the MCP server, from `agent/export_metrics.py` |

## The planted trap

The demo data hides a counter-intuitive pattern: customers who use the product more file more bug reports, report higher satisfaction, and renew more. A naive tree assumes bug reports lower satisfaction. The POC passes when the agent's adjusted analysis puts that driver at against, holds usage fixed and names it as the test's common cause, and an eval confirms the verdict against the generator's ground truth. The memo also sets a naive target, cutting bug reports 30%, so the views must flag that target once 7→6 turns against.

The generator also plants a formula (ARR from new, expansion, and churned ARR), a true driver backed by a planted A/B test, and a confounded correlation. Each one has a known answer, so the evals score the agent instead of a person grading by eye.

The generator makes churned ARR the costliest gap, so the constraint chain runs from ARR through churned ARR to renewal rate, and the drivers upstream of it lead into the trap. It also plants two unusual moves that need opposite answers:

- **A data break in month 20.** A sync bug writes some new deals twice in the changes table but not in the subscription snapshot ARR comes from. New ARR jumps, and ARR's formula stops reconciling from that month. The right response is a data initiative.
- **A business change in month 21.** Guided onboarding ships to every new account, and the onboarding rate jumps.

The A/B test gives guided onboarding to 20% of new accounts, so the test months don't move the onboarding rate enough to mark. The generator runs the unusual-move rule on its own output and reseeds when noise trips it anywhere else, so every move has a known answer. Both companies carry both moves, and the trap stays the only difference between them.

The evals check five things on both companies:

1. Code marks moves on new ARR in month 20 and the onboarding rate in month 21, and nowhere else.
2. The agent's research on each move names the right month and explanation: data for new ARR, business for the onboarding rate.
3. The agent proposes a data initiative that fixes new ARR, and none for the onboarding rate.
4. Every driver's level after run 2 still matches ground truth, so the break biased no test.
5. The constraint chain computed from the agent's tree runs from ARR through churned ARR to renewal rate after both runs.

A control company shares the strategy memo, but its data has no trap: bug reports lower satisfaction, and usage isn't a common cause. The evals run the loop on both companies, and the agent passes only if it reaches opposite verdicts on the bug-report driver. That shows it read the data rather than a familiar story.

## Components

| Component | POC version |
| --- | --- |
| Demo company | A generator that writes a B2B SaaS company's strategy memo, ~2 years of synthetic data in two installments, and the data team's dbt models and semantic models, with planted effects and ground truth, plus a control company without the trap |
| Warehouse | A DuckDB file |
| Metric layer | dbt-duckdb models and MetricFlow semantic models from the generator, and one MetricFlow metric per node from the agent |
| Tree | The proposal log, plus research, questions, and runs as records written once. The build replays the log to produce the tree at any date |
| Agent | The Claude Agent SDK in Python, with tools to read the memo, query metrics, run analyses, write research, and propose changes |
| Evals | Score the drafted tree, its formulas, each driver's level, the agent's explanation of each planted move, and the constraint chain against ground truth, on both companies |
| Views | A static React page with React Flow: a tree view (evidence strength per driver, metrics with no data yet, each target's pace, unusual moves, the biggest gap, a definition on hover, and a search that focuses the tree on one metric and everything that drives it) with an "as of" picker over the tree's decision dates; a metric view with a chart per node, with its pace line and unusual moves, its business definition on hover, a search, and a filter that hides metrics with no data; a page per metric with its definitions, targets, drivers and their research, initiatives, and questions; a page per driver with its research, planned research, initiatives, targets, and questions; a learning agenda of ranked questions with their answers, the research done and planned, and a search; a drivers view that lists every driver by how sure the company is, with its strongest research; and a details panel the views share |
| MCP server | A read-only stdio server for one company, with no model in it, that replays the log and reads the metric files. Its tools answer through the tree from the biggest gap, pull a metric, and explain a driver's evidence, with numbered nodes and drivers, and the client writes the answer. `.mcp.json` registers it for both companies |

## Not in the POC

- Initiative planning or status sync (the tree only links out), late flags on due dates, comments, and data bug reports
- Forecasting what a driver's target buys at the goal, since overlapping drivers make summed effects count twice
- A projected end value for a target
- Segment drill-downs, seasonal baselines, and marking slow drift on a node without a target
- A filter on which unusual moves raise a question, which a large tree would need
- An agenda export for the tree review, a form for adding questions, and roles
- Editing or dropping a question, and restating a driver's sign
- A Slack bot (the MCP server covers chat clients)
- Warehouse connectors beyond DuckDB
- Auth and multiple users
- Dispatching data science agents to research questions, and a console where a data scientist starts runs, steers what the agent works on, and reviews its research

## Decisions

- **Agent runtime:** the Claude Agent SDK in Python. Anyone with an API key runs the loop, and the agent design is visible in the code.
- **Views:** a static React page with React Flow, built from the replayed log and precomputed metric JSON, hosted on GitHub Pages. ELK lays the tree out when the page builds, so the views draw whatever tree the agent writes.
- **Driver tests:** transparent methods first (correlation, partial correlation, lagged regression, and the planted A/B readout), so a reader can check each piece of research. DoWhy comes later, for research on the quasi-experiment rung.
- **Metric layer:** dbt-duckdb for models and MetricFlow (Apache-2.0 since v0.209.0) for semantic models and metrics. dbt Labs is aligning MetricFlow with the Open Semantic Interchange spec, so the definitions aren't tied to DuckDB. If its Python interface is awkward for the agent, boring-semantic-layer can be added as a query layer later.
- **Data model:** the approved proposals are the only copy of the tree, and every reader replays them (see Data model).
- **Pace:** a straight line from where a target started to the target, not a projection, so a status before the date predicts nothing and counts a one-time step once.
- **Unusual moves:** a control chart on each node's month-to-month changes, using the median and MAD so one spike can't hide the next. Two years of demo data can't fit a seasonal baseline, and a chart on the level would mark growth itself.
- **Queue:** the theory of constraints. The formulas price each node's shortfall at the goal, and the queue works the costliest chain first.
- **Vocabulary:** the evidence words follow the [ESSA evidence tiers](https://www.cde.ca.gov/re/es/evidence.asp) (ESEA section 8101(21)(A)). The learning agenda, priority questions, and planned research follow the learning agendas of the Foundations for Evidence-Based Policymaking Act of 2018, as [OMB memo M-19-23](https://www.whitehouse.gov/wp-content/uploads/2019/07/m-19-23.pdf) describes them. Research that describes a node is foundational fact finding, one of the four types of evidence in M-19-23.
- **License:** Apache-2.0, matching dbt and MetricFlow.

## Milestones

1. Spec approved.
2. Mockups of the tree view, the metric view, the metric page, the drivers view, the driver page, and the learning agenda, at 1280 and 390 wide.
3. The views on a fixture: a hand-written proposal log, research, questions, runs, and metric JSON in the schemas the agent writes, served as the demo page. Alongside, a spike runs the agent on 7→6 for small versions of both companies, to test the trap early.
4. The generator, warehouse, and semantic models, with planted effects, the control company, and ground truth.
5. Loop steps 1 to 3: draft, map, and hypothesize.
6. Loop steps 4 and 5, with the evals. The views switch from the fixture to the agent's output.
7. The MCP server.
8. README with the demo, and the repo public once the loop runs on both companies.
