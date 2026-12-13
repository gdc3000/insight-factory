Driver 7→6 ("more bug reports lower product satisfaction") is **Adjusted, for**. The sign is right and the result holds up, but most of the effect could be unhappy customers filing more reports rather than bugs causing unhappiness, and the part that clearly comes first is small.

**What I recorded:**
- **R1 – comparing each account with its own average, controlling for weekly usage (412 accounts, 6 quarters):** satisfaction is 0.135 points lower (on the 1–5 scale) for each extra monthly bug report (95% CI −0.155 to −0.114). In quarters when an account files more bugs than usual, its satisfaction is lower than usual. Comparing across accounts while controlling for seats and usage gives about the same answer: −0.118 (95% CI −0.134 to −0.102).
- **R2 – bug reports from the previous quarter, controlling for seats and usage:** −0.028 points per extra monthly report (95% CI −0.047 to −0.010). This is still negative and clearly not zero, but only about a quarter the size of the same-quarter effect.

Before controls, the plain correlation was r = −0.26. Account size barely relates to bug counts or satisfaction (r ≈ 0.06 and −0.02), so it isn't driving the result, even though bug reports are a raw count that isn't divided by seats.

**Caveats for the memo's plan:**
- Bug reports and satisfaction are mostly measured in the same quarter. That can't separate "bugs frustrate customers" from "frustrated customers report more bugs."
- The lagged result supports bugs coming first, but that effect is small. Even at the larger same-quarter estimate, a typical swing in bug reports moves satisfaction by only about a tenth of a point.
- So cutting bug reports 30% through the bug bash will probably raise satisfaction only slightly. Treat it as a modest lever, not the main one.
