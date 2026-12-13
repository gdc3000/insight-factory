"""The strategy memo both companies share: the spike's memo, extended with the 2025 targets, pipeline,
success calls, and the guided onboarding test. It states the company's beliefs, right or wrong.

Both companies are Crewbook, a fictional maker of scheduling and job tracking software for trade
contractors."""

TEMPLATE = """# Crewbook strategy memo, 2025

Crewbook sells scheduling and job tracking software to trade contractors: the HVAC, plumbing, and
electrical firms that run crews of technicians. Customers pay per seat on annual contracts.

ARR closed 2024 at ${arr_2024:.1f}M, up {arr_growth_2024}% on the year. This year's goal is $50M ARR by
December 2025.

ARR moves three ways: new customers sign, existing customers add seats, and customers cancel or cut seats
at renewal. Our 2025 plan is $9.5M of new ARR, $6.5M of expansion, and churned ARR held to
${churn_target:.1f}M, down from ${churned_2024:.1f}M last year. Most of the gap closes through retention:
customers who stay and grow are cheaper than new ones.

New ARR follows qualified pipeline. Sales ops is cleaning up opportunity stages in the CRM this year, so
we can track qualified pipeline by month. Today only closed deals reach billing.

Expansion comes from accounts that add seats as more of their team uses the product, and our customer
success team keeps accounts growing: the accounts our team calls most expand the most.

Retention is the biggest lever. Our gross renewal rate, the share of ARR up for renewal that renews
before any expansion, was {renewal_2024}% last year, and the plan takes it to 93% by December 2025.
Retention starts with product satisfaction. Our quarterly in-app survey asks every active account how
satisfied it is with the product, on a 1 to 5 scale, and satisfied customers renew. We want the average
at 4.1 by the fourth quarter.

Two things move satisfaction. Customers who use the product every week get more out of it, so weekly
active usage is our leading indicator. And bugs frustrate customers: every bug report is a customer who
hit a wall. The more bug reports an account files, the less satisfied it is.

So this year we will cut bug reports per account 30% by December 2025, through a bug bash quarter that
fixes the most-reported bugs first. Weekly active usage should keep climbing as the bug bash removes
friction.

Usage starts in the first two weeks. New accounts that finish the onboarding checklist within 14 days of
signup use the product more. Growth will test a guided onboarding flow with 20% of new accounts from May
to August, and ship it to every new account if it lifts usage. We want 75% of new accounts finishing
onboarding within 14 days by December.
"""


def render(numbers: dict, targets: dict) -> str:
    return TEMPLATE.format(churn_target=targets["churned_arr_ttm"], **numbers)
