Driver 7→6 ("more bug reports lower product satisfaction") reaches the **Adjusted** level, and the evidence is **for** it. But the data can't show which causes which, so it doesn't yet justify the memo's plan to cut bug reports 30%.

**The four results I recorded** (412 accounts, 6 quarters):
- **R1, simple correlation (Observed):** accounts that file more bug reports in a quarter score lower on satisfaction that same quarter (r = −0.26, 95% CI −0.30 to −0.22).
- **R2, regression controlling for weekly usage (node 8) and paid seats:** each extra bug report per month goes with satisfaction about 0.12 points lower on the 5-point scale (CI −0.134 to −0.102). Bug reports barely track account size or usage, so these controls change almost nothing.
- **R3, each account compared with its own average, controlling for usage:** in quarters when an account reports more bugs than usual, its satisfaction is 0.135 points lower than usual (CI −0.155 to −0.114). This rules out stable differences between accounts as the explanation.
- **R4, bug reports one quarter earlier:** the effect on next quarter's satisfaction is much smaller, about −0.03 points per extra report (CI −0.047 to −0.010).

**Why this matters for the bug bash:**
- **Direction is unclear.** Unhappy accounts may file more bug reports, rather than bug reports making accounts unhappy. Last quarter's satisfaction predicts this quarter's bug reports about as well (r = −0.08) as last quarter's bugs predict this quarter's satisfaction (r = −0.06).
- **The carry-over is weak.** The lagged effect is smaller than you'd expect just from how much an account's bug count persists from one quarter to the next.
- **The effect is modest even if it's causal.** A 30% cut is about 0.6 fewer reports per account per month, which by the same-quarter estimate works out to roughly 0.07 points of satisfaction.
- **Bug reports measure complaints, not bugs.** Fixing the most-reported bugs may not reduce reports from customers who are dissatisfied for other reasons.

**One result points the other way, and I left it out of the level.** A lagged version of R3 came out positive (+0.044, CI +0.019 to +0.069), which on its face counts against the driver. I think it's mostly a statistical artifact: with only 6 quarters per account, comparing each quarter with the account's own average pushes a lagged estimate upward when the same-quarter link is strongly negative. It's explained in R4's caveat. If you count it as against, the level drops to against at the Adjusted rung.

The next step would be a test where bug fixes go out independently of complaints, such as a staggered bug-bash rollout across accounts.
