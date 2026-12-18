Most companies watch their metrics on a dashboard, which shows what moved but not why. Some go further and draw a tree of what drives what. But the links in that tree are guesses, and testing them is manual work that never makes it back into the tree.

Insight Factory connects the tree to the data, so an AI agent can reason over both. It works through metric definitions written to an open standard, so it isn't tied to any one data system.

Here it runs on Crewbook, a made-up software company. Boxes are metrics with targets, and lines are claims about what drives what. The dots show how strong the evidence is, and orange means the evidence argues against the claim. The bold path marks the biggest gap: churned ARR.

The metrics view charts every number against its target and flags data problems, like this one on new ARR.

The drivers view ranks every link by how sure the company is, and says what each test found.

The learning agenda ranks the open questions, including the ones the data raised on its own.

Here's how it got there. In July 2025, the agent drafted the tree from the company's strategy memo, and every link started untested.

With eighteen months of data, the agent tests each link. The memo says bug reports hurt satisfaction and sets a target to cut them thirty percent. But heavier users file more bugs, and they're happier. With usage held fixed, bug reports move nothing, so the target gets flagged.

Six more months of data land. Code marks two unusual jumps before the agent explains either one.

New ARR's jump is a sync bug that counted deals twice, so the agent proposes a data fix. The onboarding jump is real: guided onboarding shipped to every new account. And an A/B test makes onboarding's effect on usage strong.

Every verdict shows its work: the method, the effect, and what the analysis held fixed.

A control company shares the same memo, but there, bug reports really do hurt satisfaction. The agent reaches the opposite verdict, because it read the data.

People approve every change the agent proposes, and each decision is a commit, so the whole history replays.

Under the hood, the data stays in the warehouse: here, a DuckDB file, with dbt models and MetricFlow semantic models on top.

The agent, built on the Claude Agent SDK, reads the memo and writes a MetricFlow metric for each box. Approved changes land in a log in git, which builds these views and a server you can ask from Claude.

To bring in a new company, its data team supplies the dbt and semantic models, leadership supplies the strategy memo, and the agent drafts the rest for people to approve.
