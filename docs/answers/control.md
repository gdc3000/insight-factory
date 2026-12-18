# Crewbook: how we're doing and what to focus on in Q1 2026

*This uses data through December 2025, so "next quarter" means Q1 2026.*

## Where we are
**Node 1 (ARR) missed its target.** It was $46.2M in December 2025 against a $50M target, a miss of $3.8M. ARR still grew 27% over the year.

The parts of ARR stopped adding up in August 2025. From then on they run about $0.3M a month higher than ARR. The cause is a data error in node 2 (new ARR), explained below.

## Where the gap comes from
1. **Node 4 (churned ARR) is the biggest cost.** It was $4.5M over the last 12 months against a ceiling of $2.4M. That overshoot costs ARR $2.1M. Node 3 (expansion ARR) costs another $1.1M: it reached $5.4M against a $6.5M target. Node 2 (new ARR) reports $1.0M ahead of target, but that number is overstated.
2. **Inside churn, node 5 (gross renewal rate) is the problem.** It was 88.5% against a 93% target, a miss of 4.5 points. That miss alone accounts for $1.7M of the churn overshoot.
3. **We don't know what drives renewal.** The only driver tracked into renewal is 8→5 (product satisfaction raises renewal), and it's **Untested**. The research that would test it, I6, isn't due until March 2027. Separately, the satisfaction score is missing for accounts that churn, because they stop answering the survey. Initiative I1 would fix that gap, but it has no due date.

## Data issue to correct first
Starting in August 2025, the CRM sync has counted roughly twice as many sales new deals as before. Signups and billed accounts did not rise to match (R15). The error adds about $0.2–0.4M a month to new ARR.

Over the five months from August to December, that comes to about $1.0–2.0M. That is enough that new ARR's reported $1.0M lead may not be real. Until I9 (deduplicating the sync, due February 2026) is done:
- don't treat new ARR as a success
- don't trust the parts-of-ARR breakdown after July 2025

## What the evidence says about the rest of the tree
- **Strong:** 11→9 (finishing onboarding raises weekly usage, R12) and 9→8 (higher usage raises satisfaction, R9). Both were shown in a randomized test. Node 11 (onboarding completion) is already at 96.2%, far above its 75% target, so there's little left to gain from pushing it further.
- **Promising:** 10→8 (fewer bug reports raise satisfaction, R3) and 9→3 (more weekly usage leads to seat expansion, R7).
- **Not supported:** 10→9 (fewer bugs raise usage, R10) and 7→3 (more success calls drive expansion, R13). In R13, the apparent link came from bigger accounts both getting more calls and expanding more.
- **Untested:** 8→5 (satisfaction raises renewal), plus 6→2 (pipeline drives new ARR). Node 6 (qualified pipeline) isn't measured yet.

Two targets depend on 8→5, the untested link: node 8 (product satisfaction, 4.06 against 4.1) and node 10 (bug reports per account, 2.04 against a ceiling of 1.4). As things stand, we can't show that hitting either one would reduce churn.

## Recommended focus for Q1 2026
1. **Finish I9 by February.** We need clean new ARR numbers before planning around them.
2. **Find out what drives renewal (node 5).** It's the largest gap, and its only driver is untested.
   - Pull I6 forward, or set up an earlier interim read, instead of waiting until March 2027.
   - Give I1 an owner and a date, so we have satisfaction scores for the accounts that churn.
   - Look for other possible causes of non-renewal beyond satisfaction (open question Q6).
3. **Close out the overdue experiments.**
   - I3 (bug-fix test of 10→8) is due in January. It can't be read until I7 records which accounts got the fixes early, and I7 has no due date.
   - I2 and I5 were both due in December 2025 and are still open.
   - I2 is less urgent now that R9 has shown 9→8 is Strong.
   - I5 would settle the success-calls question (7→3). Until then, don't add customer success calls to drive expansion.
4. **Treat bugs as a satisfaction lever, not a usage lever.** The evidence doesn't show that fixing bugs raises usage (10→9). It also doesn't yet show that higher satisfaction reduces churn (8→5).

On expansion (node 3), the most promising route is 9→3: more weekly usage leading to more seats. I8 will test it properly, and is due in September 2026.
