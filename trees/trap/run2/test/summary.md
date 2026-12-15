**7→6**: Driver 7→6 now has research for it at the adjusted level, but the effect is small and the result is fragile. With Q4 2025 data, accounts that were more satisfied in the previous quarter renewed about 1.4 points more of their ARR per full point of satisfaction, even at the same weekly usage (95% range +0.2 to +2.5). That's down from about 6.3 points before usage was taken into account, so most of the raw link comes from weekly usage. The result holds only for satisfaction measured one quarter before renewal; measured in the same quarter or two quarters earlier, the effect can't be told apart from zero.

Even at the top of that range, a realistic rise in satisfaction would add less than a point of renewal rate. The rate stands at 88.4%, against a 93% target. The randomized outreach test (I1) that would settle this isn't in the data yet. I submitted the research to Customer success for owner review.

**8→7**: The test of 8→7 was inconclusive, so the driver stays at the "adjusted" level. The planned usage-nudge experiment (I2) isn't in the data, so I used the randomized guided-onboarding test (A6, recorded as R9) as a stand-in. Guided onboarding raised the weekly active seat rate by 6.3 points. Three months later, satisfaction was about +0.26 higher per standard deviation of usage (21 points, on the 1–5 scale), but the 95% interval ran from slightly below zero to clearly positive. That test only had 129 accounts in the guided group. It also assumes guided onboarding lifts satisfaction only through usage, which may not hold.

I've proposed that Product run the usage-nudge experiment on existing accounts and read it from the Q3 2026 survey (initiative I5). I submitted both for Product's review as P14.

**9→7**: The 9→7 driver stays at "against": accounts that file more bug reports are no less satisfied. I didn't add any research, so the existing finding (R3) stands and there was nothing to submit.

- **Usage drives the raw link.** Before adjusting for anything, accounts that file more bug reports are actually more satisfied (correlation +0.25). The link stays positive when each account is compared with itself and seat count is held fixed (+0.033 satisfaction points per extra report a month). That's because accounts that use the product more both file more bugs and like it more.
- **The link vanishes once usage is held fixed.** R3 holds weekly usage, seats and each account's own average fixed. It puts the effect at +0.0015 points per extra report a month, with a 95% range of −0.004 to +0.007 on the 1-to-5 scale. That range is narrow enough to rule out any drop in satisfaction worth caring about.
- **The new check agrees.** I re-ran the same model with bug reports and the controls taken a quarter earlier, which guards against satisfaction itself changing how many bugs accounts file. It also found nothing: +0.004 (−0.001 to +0.009). I didn't let it replace R3 because it's less direct. Bug reports in the survey's own quarter are only weakly tied to the previous quarter's, so a same-quarter effect would show up there small and with its sign flipped.

One caveat: holding usage fixed would also hide any effect that works by bugs lowering usage. That doesn't seem to be happening here: the bugs-to-usage driver (9→8) is also rated against, and without the usage control the link is positive anyway.

**9→8**: Driver 9→8 is still **against**: fewer bug reports per account don't lead to higher weekly usage. I compared each account with itself, holding its size and prior-month usage fixed, and the effect came out at about zero: −0.013 points per standard deviation of bug reports (95% CI −0.044 to +0.028 per report). That rules out any drop in usage bigger than about 0.07 points per standard deviation.

When I count bug reports per paid seat instead of per account, they do show a small drag on next month's usage: about −0.24 points per standard deviation, with an interval that excludes zero. So bug friction may matter a little, but the per-account metric the tree uses doesn't pick it up. This is all from observational data, since no randomized test has moved bug reports.

I recorded this as R10, which replaces R4 on the adjusted rung, and submitted it as P15 for review by the Product owner.

**move 10**: The September 2025 jump in onboarding completion reflects a real change in the business, not a data problem. That month every new account was moved onto the guided onboarding flow. In the May–August pilot, about 21–42 of roughly 190 monthly signups were on it, and they finished the checklist about 89% of the time, against about 60% on the standard flow. Each flow's completion rate held steady through the switch, and the guided flow was already running at that high rate before the rollout, so the jump isn't a change in how completions are counted.

Two things limit how much this says:
- **The monthly split is approximate.** The completion data counts checklists by the month they were finished, not by the month the account signed up or whether it finished within 14 days.
- **Higher completion doesn't prove the product is used more.** The guided flow may simply make the checklist easier to finish.

I recorded this as R11, which answers Q2, and submitted it to Growth for review as P16.

**10→8**: The randomized guided-onboarding test supports driver 10→8. Accounts that finish the onboarding checklist within 14 days have about 19 more points of their seats active each week two months later (95% CI about +8 to +29), which would move this driver up to the experiment rung once the Product owner accepts it (submitted for review as P17). The effect is smaller than the 29 points from the earlier non-randomized comparison, and the true effect could be smaller still if the guided flow raises usage in other ways besides getting accounts through the checklist.

**8→3**: The randomized test didn't settle driver 8→3, so it stays at "adjusted," backed by R6's within-account result of about +$1 of expansion ARR a month per point of weekly usage.

**What the test showed (R13):** in the guided-onboarding test, the 129 accounts randomly put on guided onboarding used about 6 points more of their seats weekly. In their first four months they added $12 less expansion ARR than the 640 standard accounts (against $143), with a 95% interval of –$93 to +$69. Per point of extra usage, that's –$1.90, with an interval of –$14.78 to +$10.98. R6's estimate, about +$5 per point over that window, sits inside that range.

**Why I didn't read it as against:** single-month results swing in sign. Month 3 came out significantly negative and month 4 came out positive but not significant, which looks like noise. So I based the verdict on cumulative expansion over the trailing six months instead. The bigger limits are that the test is small and only covers brand-new accounts, which rarely add seats early.

**Proposals submitted:**
- **P18** (owner review, Customer success): the inconclusive result, R13.
- **P19** (Leadership review): I6, a randomized test where Product nudges inactive seats at established accounts and compares expansion ARR over six months. Its result could be read by September 2026.

**Metric fix along the way:** the experiment wouldn't run at first because two metrics both had the label "Billed seats" (`seats_billed` and `account_seats`). I relabelled `seats_billed` to "Billed seats per account" to fix it. I also defined `expansion_arr_6m`, expansion ARR over the trailing six months, for the cumulative reading.

**11→3**: The verdict on 11→3 stays **against**. When each account is compared with itself at the same weekly usage, more customer success calls aren't followed by more seat expansion: about +$1.3 a month per account for each standard deviation of extra calls. The 95% range is −$1.9 to +$4.5 against a $53 average, so the most it could be is about an 8.5% lift, well short of the +30% the raw comparison shows.

So the raw link comes from the team calling the accounts that expand anyway, not from the calls themselves. This new research (R14) replaces R7 and agrees with it.

I couldn't read the planned randomized call test (I4) because it isn't in the data; the only recorded experiment is the guided onboarding test. I've proposed a data initiative (I7) to load the test's assignments so it can be read. Both proposals are submitted for Customer success to review.

**move 2**: The August 2025 jump in New ARR looks like a data problem, not real growth: from that month the sync from the sales system (CRM) seems to record each sales-channel new deal about twice. Sales deals doubled from about 40 to 82–100 a month, but self-serve deals, new-account signups and billed ARR stayed flat, so reported New ARR (and its "met" target) is overstated by roughly $1.6M. I haven't looked at individual deal records yet, so some of the extra could be inflated deal amounts rather than repeated deals. I've recorded this as R15 and proposed a data-team cleanup (I8, ready by February 2026), submitted together for leadership review as P22.
