Driver 7→6 ("More bug reports lower product satisfaction") is now at **against, on the adjusted rung**. None of the four analyses shows bug reports lowering satisfaction, and three of them rule out any effect that would matter.

| | Method | Held fixed | Bug-report effect on satisfaction (95% interval) | Direction |
|---|---|---|---|---|
| R1 | Correlation | nothing | r = +0.23 (+0.19 to +0.26) | against |
| R2 | Regression | usage (node 8), account seats | +0.009 per report (−0.009 to +0.027) | against (no effect that matters) |
| R3 | Each account compared with its own average | usage (node 8), account | +0.022 per report (+0.001 to +0.044) | against (wrong sign) |
| R4 | Regression on the previous quarter's bug reports | usage (node 8), account seats | −0.012 per report (−0.032 to +0.007) | against (no effect that matters) |

**Why it's against:**
- **Usage explains the raw link.** Accounts that use the product more file more bug reports (r = +0.47) and are also more satisfied. That's why, before any controls, more bug reports go with *higher* satisfaction.
- **Comparing like with like, the effect is about zero.** For accounts with the same usage and size, the estimate is near zero and the interval is narrow. Take the most negative value it allows, including a delayed effect a quarter later. The memo's planned 30% cut (about 0.6 fewer reports a month from an average of 2.0) would then raise satisfaction by at most about 0.02 points on the 1–5 scale. Scores vary by about 0.48 points across account-quarters, so that gain is negligible.
- **Within an account, the sign is wrong.** In quarters when an account files more bug reports than usual, its satisfaction is slightly higher.

**Caveat:** bug reports are a raw count per account, not scaled by seats or usage. They seem to track how much an account uses the product more than how much it struggles. Cutting them 30% is unlikely to raise satisfaction, so the bug bash would need a different justification.
