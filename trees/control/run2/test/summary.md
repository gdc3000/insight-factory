**8→5**: The data still can't tell whether higher product satisfaction (node 8) raises the gross renewal rate (node 5), so 8→5 stays inconclusive. Satisfied accounts do renew more, but weekly usage drives both, and most of the link goes with it. With usage, account size and bug reports held fixed, the effect is +1.1 renewal-rate points per survey point (95% interval −0.04 to +2.3). Even at the top of that range, raising satisfaction by 0.1 points (about what the plan aims for) would lift renewal by only about 0.2 points.

Comparing each account only with itself gave a negative, wider estimate. Accounts renew once a year and their satisfaction barely carries from one quarter to the next, so that version has little signal. The only experiment in the data, the guided onboarding test, can't isolate satisfaction because onboarding also changes usage.

I submitted two proposals, both to Customer success:
- **The result (R8):** it replaces the earlier inconclusive result on the same rung.
- **A randomized test (I6):** a random group of accounts would get something that should raise satisfaction without changing usage, such as priority fixes for the bugs they report. Comparing their renewals with everyone else's would settle the question, with results readable around March 2027. I named Product to run it, though the proposal was routed to Customer success for review.

**9→8**: Driver 9→8 is supported at the experiment level: in the randomized guided-onboarding test, guided accounts used the product 7.2 points more each week and rated it higher five months later. That works out to +0.016 satisfaction points per point of usage (95% CI +0.003 to +0.030), close to the earlier within-account estimate. I sent this as proposal P17 for Product to review.

The finding is weaker than it looks, for three reasons:
- **I chose the timing after seeing a weaker result.** I first read the outcome three months after assignment, and that result was inconclusive (+0.007, 95% CI −0.006 to +0.021). I tried five months only after seeing it. A reviewer should know I looked twice.
- **It's a stand-in test.** The planned usage-nudge experiment (I2) isn't in the data, so this result doesn't deliver it. The onboarding test only measures usage's effect if guided onboarding raises satisfaction purely through usage. If the guidance itself pleases customers, the effect is overstated.
- **The sample is small.** The five-month result rests on 97 guided accounts, and 189 later-assigned accounts don't reach five months by December 2025.

I tried to propose a data fix to load the usage-nudge experiment's results. The tool rejected it because it doesn't make a node measurable or fix one, so nothing was filed. Product would need to load that data some other way for I2 to be read.

**10→8**: Driver 10→8 stays at adjusted, and I recorded no new research on it. The bug bash test that was meant to settle it can't be read yet, because the data don't record which accounts got the fixes early.

- **Existing evidence still holds.** R3 found that in quarters when an account files more bug reports than usual, it rates the product lower, by about 0.135 points per extra monthly report. That holds even after accounting for its weekly usage and seat count. The plain correlation points the same way (r = -0.29).
- **Bug bash test isn't in the data.** The staggered bug bash test (I3, due this month) can't be read. The only experiment recorded is the guided-onboarding test. It works through usage, so it can't isolate the effect of bugs.
- **Why I didn't record the one-quarter-lag check.** I also checked whether last quarter's bug reports predict this quarter's satisfaction. That gave a small positive link (+0.025). But a bad quarter for bugs tends to be followed by a better one, and that alone would produce about that number even if bugs only hurt satisfaction in the quarter they happen. So it neither adds to nor undercuts R3. It does suggest the satisfaction hit doesn't carry over into the next quarter. I didn't record it because research I write would replace R3 on the same rung.

I proposed one data initiative (I7) and submitted it as P18 for Engineering's review. It would load the bug bash's early-fix assignments into the data so I3 can be read against Q4 2025 satisfaction.

**10→9**: The driver 10→9 is still rated "against." When an account files more bug reports than usual, its weekly usage the next month isn't any lower, even after accounting for how much it was already using the product. That's +0.002 points of usage per extra report (95% CI −0.04 to +0.04), so any drop that mattered is ruled out. In the same month, accounts that use the product more also file more bug reports. That pull runs the other way, and holding last month's usage fixed separates it out.

One caveat: bug reports per account stayed flat at about 2.0 every month through 2024 and 2025. The bug bash never cut them, so the data can't show what a large company-wide cut would do. I submitted this as one proposal for Product's owner review (research R10, which replaces R4).

**move 11**: The September 2025 jump in onboarding completion is a real business change, not a data problem: the guided onboarding flow went from a test to every new account that month. Guided accounts went from 12–21% of signups in May–August to 100% from September. In the test, about 89% of guided accounts finished the checklist, against about 61% of standard accounts, and that gap matches the 29-point jump. I recorded this as R11 and submitted it to Growth as P20, which answers Q2; the metric needs no fix.

The by-flow rates are approximate because completions are counted in the month they happen, not by signup month. I also can't rule out that the guided checklist is simply easier to finish. Against that, the randomized guided-onboarding test also raised weekly usage (R9), which suggests customers really did change how they use the product.

**11→9**: The randomized test supports driver 11→9: getting more new accounts through onboarding within 14 days does raise weekly active usage. I wrote this up as research R12 and submitted it as proposal P21 for Product to review.

- **What the test showed:** accounts randomly given the guided onboarding flow finished onboarding about 35 points more often within 14 days. Two months after signup, they had about 6.5 points more of their seats active each week (55.8% for standard accounts).
- **Size of the effect:** that works out to about 1.9 points of weekly usage for every 10 points of completion (95% interval 0.8 to 2.9). That's roughly two-thirds of the earlier non-experimental estimate of 2.9 (R5).
- **Main caveat:** the estimate counts everything the guided flow does for usage as coming through onboarding completion. If the flow also raises usage in other ways, such as teaching features directly, finishing onboarding on its own does less. The guided group was also small (129 of 769 accounts), and usage was only read two months after signup.

R12 delivers the planned research I4. If Product accepts it, the driver moves up to the experiment level.

**7→3**: Driver 7→3 stays **against**: extra customer success calls don't lead to more expansion ARR. When an account gets more calls than usual, its expansion two months later doesn't rise (−$6.2 per extra call, 95% CI −$13.2 to +$0.7), and the one-month lag gives the same answer. The raw link of about +$32 per call only appears because bigger accounts both get more calls and expand more.

I recorded this as R13 and submitted it to Customer success for review as P22. The randomized outreach test (I5, due 2025-12) isn't in the data yet; guided onboarding is the only recorded experiment. I5 would rule out one remaining doubt: the team may call accounts when they're in trouble, which could hide a real benefit.

**9→3**: The 9→3 driver (more weekly usage leads accounts to add seats) stays at the adjusted level, backed by the earlier within-account evidence. The randomized guided-onboarding test, which raised usage by about 6 points, doesn't settle it yet.

- **Test result:** the test's effect on seat expansion flips sign from month to month. At three months it was negative, and that interval excludes zero. At four and five months it was positive (about +$4 per account per point of usage), but the intervals include zero.
- **Why it's noisy:** the 769 test accounts are new, so few have had time to add seats. With that few accounts, one month of expansion is too lumpy to read.
- **What I recorded:**
  - **R14:** the test result, marked inconclusive, so it doesn't change the driver's level.
  - **I8:** a proposal for Product to re-read the test in September 2026, once every test account has a full year of history.
- **Submitted to:** Customer success reviews R14 and Leadership reviews I8.

**move 2**: New ARR's August 2025 jump comes from a data problem, not more business. From August, the CRM sync records about twice as many sales new deals as before: 82 against 40 in July, and 84–100 a month since. Meanwhile, signups, self-serve deals and growth in billed accounts stayed at their usual levels.

That matches the ARR formula for node 1 drifting away from billing ARR, starting at +$0.30M in August and reaching +$1.71M by December. It also means New ARR's "met" target is probably overstated. I haven't checked individual CRM records yet to confirm the extra deals are duplicates, because the metric layer can't deduplicate deals. I've proposed that the data team deduplicate the sync and add a check that every new deal matches a signup and a billed account.
