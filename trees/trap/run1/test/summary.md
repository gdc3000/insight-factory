**7→6**: The test of 7→6 came out inconclusive. Satisfied accounts do renew more, but most of that is because they also use the product more each week. Once weekly usage is held fixed, satisfaction's own effect is too small and uncertain to tell apart from zero.

- **Before accounting for usage:** a 1-point rise in last quarter's satisfaction went with about 6.3 more points of renewal rate (95% interval +5.0 to +7.6). This compares accounts in the same segment and holds account ARR fixed.
- **After holding weekly usage fixed:** the effect fell to about 1.3 points (95% interval −0.1 to +2.8). One standard deviation of satisfaction is worth at most about 1.4 renewal points, while the renewal target needs about 6 more points. So weekly usage (node 8) drives both satisfaction and renewals. Bug reports barely changed the result.
- **Limits:** the survey data only start in March 2024, so the analysis covers renewals from June 2024 to June 2025. Most accounts appear only once because contracts renew yearly. The analysis can't rule out that usage raises renewals partly by raising satisfaction.

I recorded this as research R1 and proposed one study, I1. In it, Customer success would randomly pick accounts that scored 1–3 on the survey and renew in Q4 2025, and fix their complaints without changing how much they use the product. Comparing their renewals with a control group would settle whether satisfaction alone moves renewals, with results readable in January 2026. Both went to Customer success for review as proposal P5. Because the verdict is inconclusive, the driver stays at untested.

**8→7**: Driver 8→7 is supported at the adjusted rung, but the effect I could confirm is small. When an account's weekly active seat rate rose by 21 points (one standard deviation), its satisfaction the next quarter rose by 0.018 on the 1–5 scale (95% CI +0.003 to +0.032). That's after comparing each account with its own average and holding bug reports per account fixed.

- **Same-quarter link is much larger:** satisfaction moves about 0.24 points with usage in the same quarter, with a narrow interval. That holds whether accounts are compared with their own average or with others in the same segment, but it can't rule out satisfied accounts simply using the product more. The one-quarter lag does rule that out, but it may miss an effect that shows up within the same quarter.
- **Bug reports don't explain it:** holding them fixed left the link intact, so I didn't name a common cause.
- **Gaps in the data:** usage data start in 2024-03, so the lagged test only covers 2024-06 to 2025-06. It leaves out 2,034 account-quarters with no earlier usage data, and those accounts were somewhat less satisfied.

I also proposed a test for Product: randomly give some accounts in-product prompts to use it more and compare their Q4 2025 survey scores with the others'. Results can be read in 2025-12. Both items went to Product's owner as proposal P6.

**9→7**: The evidence goes against driver 9→7: accounts that file more bug reports are not less satisfied. At first glance they look more satisfied (correlation +0.25), but that's because accounts that use the product more each week both file more bugs and like it more. Once weekly usage and seat count are held fixed and each account is compared with its own average, the effect is about zero: +0.0015 points per bug report on the 1-to-5 scale, with a 95% interval of −0.004 to +0.007. Even the most negative end of that range is too small to matter. Bug reports from a quarter earlier show no effect either.

One limit: this counts every bug report the same, so severe or unresolved bugs could still hurt satisfaction. I recorded this as research R3 and submitted it to Product for review as proposal P7.

**9→8**: The data go against driver 9→8. Accounts that file more bug reports actually use the product more (r = +0.39), because heavy users run into and report more bugs. Comparing each account with its own history and holding its usage the month before fixed, more bug reports have no effect on next month's weekly usage (−0.01 points per report, 95% CI −0.05 to +0.03). That interval is narrow enough to rule out a drop that would matter.

I recorded this as R4 and submitted it for leadership review as proposal P8. One limit: bug tickets only count the friction customers report, so friction that makes seats stop using the product without anyone filing a ticket wouldn't show up here.

**10→8**: The data support driver 10→8, so it moves to the adjusted rung. New accounts that finished the onboarding checklist within 14 days had about 29 points more of their paid seats active each week (95% CI +27.6 to +30.1). That gap held for accounts of the same size from the same sales channel, and the result was about the same comparing within segment or within onboarding flow.

This is still observational. More motivated accounts may both finish the checklist and use the product more, so part of the gap could be that rather than onboarding itself. I've proposed having Growth analyse the guided-onboarding test that randomly assigned new accounts from May to August 2025, so we can tell how much onboarding itself raises usage. Results could be read by November 2025.

Both proposals went to Product for review:
- **P9:** the research finding.
- **P10:** the guided-onboarding test proposal.

**8→3**: The data support driver 8→3. When an account has more of its seats active each week, it adds about $1.03 more expansion ARR the next month for each extra point of usage (95% CI $0.88 to $1.17). One standard deviation more usage (about 23 points) means about $23 more, against an average of $52 per account-month.

This holds when each account is compared with its own average and its billed seats and customer success calls are held fixed. That puts the driver on the adjusted rung, but it's observational. It doesn't rule out things that change over time and raise both usage and seat growth, like a customer hiring or starting a new project. The finding (R6) has been submitted for Customer success to review as P11.

**11→3**: The evidence goes against 11→3: customer success calls don't appear to drive expansion. Accounts the team calls more do expand more, but only because the team calls bigger accounts more. Comparing accounts in the same size segment with similar weekly usage, one more standard deviation of calls the month before goes with −$9 of trailing-12-month expansion ARR (95% range −$24 to +$5, against an average of $520), compared with +$167 before accounting for size. That rules out the payoff the strategy memo assumes. It can't rule out a small benefit hidden because calls also go to struggling accounts, so I proposed a randomized call test for customer success, readable in January 2026. Both went to Leadership as one proposal.
