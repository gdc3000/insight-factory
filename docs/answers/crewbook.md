# Crewbook: where we stand and what to focus on in Q1 2026

*This is as of January 7, 2026, using data through December 2025.*

## Where we stand

**We missed the 2025 ARR goal.** Node 1 (ARR) ended at **$46.1M against a $50M target, $3.9M short.** It still grew 27% over the year.

One caution first. Since August 2025 the CRM sync has been recording sales-channel new deals about twice (R15). That adds roughly $0.2–0.45M a month to node 2 (new ARR), and the ARR formula has run $0.3M a month over reported ARR since then. So node 2 (new ARR) showing **"met by $1.0M"** is overstated, and much or all of that beat may be the duplicates. I8 (the de-duplication fix, owned by the data team, due February 2026) corrects node 2 and node 1. Until then, treat both numbers with caution.

## Where the gap comes from

1. **Node 4 (churned ARR) is the biggest drag.** It was $4.5M over the last 12 months against a ceiling of $2.4M, which cost ARR **$2.1M**. Node 3 (expansion ARR) cost another $1.1M: it reached $5.4M against a $6.5M target.
2. **Below node 4 sits node 6 (gross renewal rate).** It was 88.4% against a 93% target, **4.6 points short**, which accounts for $1.8M of the churn miss.
3. **Node 6 is as far as the arithmetic goes.** Below it, the only lever in the tree is driver 7→6 (product satisfaction raises renewal).

## What the evidence says about the drivers behind the gap

- **7→6, satisfaction to renewal: Promising, but the effect is small.** R8 found about 1.4 points of renewal per full point of satisfaction (on a 5-point scale). Node 7 (satisfaction) is at 4.07 against a 4.1 target, nearly on target, yet renewal missed by 4.6 points. R8 also found that most of the raw link comes from heavier usage, not satisfaction itself. **Satisfaction is very unlikely to be the main reason renewal is low.**
- **8→7, usage to satisfaction: Promising, also small.** In R2 it may partly run in reverse: satisfied accounts use the product more.
- **10→8, onboarding to usage: Strong.** This comes from a randomized test (R12): about 19 more points of seats active each week. Node 10 (onboarding completion) is at 96.2%, well ahead of its 75% target. This lever has been pulled hard already, and it only reaches new accounts.
- **9→7 and 9→8, bug reports to satisfaction or usage: both Not supported** (R3, R10). Bug reports don't move either one. **The node 9 (bug reports) target rests on 9→8, which doesn't hold**, so the 2.10 against 1.4 miss shouldn't drive priorities.
- **For node 3 (expansion), 8→3 (usage drives seat growth) is Promising** (R6). **11→3 (more customer-success calls drive expansion) is Not supported** (R14): the team calls accounts that were going to expand anyway.

## What to focus on in Q1 2026

1. **Find out what actually drives renewal.** Our only mapped lever for the biggest gap is weak, so we don't yet know what is behind node 6. Q5 and Q6 ask exactly this and are still open. R8's hint is to look at usage's direct effect on renewal, which the tree doesn't include yet.
2. **Read I1 on time.** I1 is customer success's randomized outreach to unhappy accounts before renewal, due January 2026. It is the direct test of 7→6. If the effect stays small, stop putting renewal hopes on satisfaction.
3. **Chase I2.** I2 is product's usage-nudge test read on satisfaction. It was due December 2025 and is still open. I5 repeats that design on existing accounts and isn't due until September 2026.
4. **Land I8 in February** so node 1 (ARR) and node 2 (new ARR) can be trusted again before anyone celebrates the new-ARR result.
5. **Unblock I4.** I4 tests whether customer-success calls cause expansion and is due January 2026. It can't be read until I7 loads the test's account assignments, and I7 has no due date. Give it one.
6. **Revisit the targets that rest on weak drivers.** Drop or rethink the node 9 (bug reports) target. Don't count on more onboarding (node 10) to close the expansion or churn gap, because its route to ARR passes through drivers that are only Promising.

Two smaller items: node 5 (qualified pipeline) isn't measured, so 5→2 (pipeline drives new ARR) is Untested and no data initiative is set up to fix that. And I6, product's randomized usage-activation test on expansion, due September 2026, is what would firm up 8→3.

I can't say how much any of these would add to ARR. That would need a forecast, and the tree doesn't price drivers.
