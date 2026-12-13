**Driver 7→6 ("More bug reports lower product satisfaction") is at the Adjusted level, and the evidence supports it.**

I saved three pieces of research, all using 412 accounts over the six quarters through June 2025:

- **R1, simple correlation (Observed):** accounts that file more bug reports in a quarter report lower satisfaction that quarter. r = −0.26 (95% CI −0.30 to −0.22).
- **R2, comparing each account with itself (Adjusted):** this regression also holds weekly active usage (node 8) fixed. When an account files one more bug report per month than it usually does, its satisfaction that quarter is about 0.13 points lower on the 1–5 scale (CI −0.155 to −0.114). A version that compares accounts with each other, holding usage and number of paid seats fixed, gives almost the same answer (−0.118). Bigger accounts don't file noticeably more bugs, so account size isn't driving this.
- **R3, bugs last quarter against satisfaction this quarter (Adjusted):** this holds usage and seats fixed. More bug reports last quarter still predict lower satisfaction now, but by only about 0.03 points per extra monthly report (CI −0.047 to −0.010).

**Why it's at Adjusted:** every estimate has the expected negative sign, and none of the ranges includes zero, with or without controls and in both the same-quarter and next-quarter models.

**Caveats:**
- **Most of the link is within the same quarter.** That fits bugs lowering satisfaction, but it also fits unhappy customers reporting more bugs. The next-quarter effect is real but about a quarter the size, so cause and effect aren't fully separated.
- **The effect per report is modest.** One extra bug report a month goes with about 0.1 points of satisfaction on a 1–5 scale.
- **The memo's 30% cut may not move satisfaction much.** Accounts average about 2 reports a month, so a 30% cut is about 0.6 fewer reports a month. If the same-quarter estimate is causal, that's roughly +0.08 satisfaction points. Using the next-quarter estimate, it's under +0.02.
