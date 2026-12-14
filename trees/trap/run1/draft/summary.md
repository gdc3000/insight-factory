I've drafted the goal tree from the strategy memo and submitted it as four proposals, one per decider: Leadership, Customer success, Product and Sales. Ten of the 11 measures are mapped to metrics. Qualified pipeline can't be measured yet.

**The tree (latest values are June 2025)**
- **1. ARR (the goal):** $40.9M now, target $50M by Dec 2025. It's defined as last year's ARR + new ARR + expansion ARR − churned ARR, and that sum matches billing exactly in every month.
  - **2. New ARR, trailing 12 months:** $8.7M, target $9.5M.
    - **5. Qualified pipeline:** not measured. It needs CRM opportunity stage history, which sales ops is still cleaning up. Driver 5→2 (+).
  - **3. Expansion ARR, trailing 12 months:** $4.6M, target $6.5M. Drivers: weekly active usage 8→3 (+) and customer success calls per account 11→3 (+).
  - **4. Churned ARR, trailing 12 months:** $4.5M, target $2.4M. It's defined as ARR up for renewal × (1 − gross renewal rate), which also matches exactly.
    - **6. Gross renewal rate, trailing 12 months:** 86.9%, target 93%. Driver: satisfaction 7→6 (+).
      - **7. Product satisfaction (quarterly average, 1–5):** 4.00 in Q2, target 4.1 by Q4. Drivers: usage 8→7 (+) and bug reports 9→7 (−).
        - **8. Weekly active usage:** 59.3% of paid seats active each week. No target, since the memo only says it should keep climbing. Drivers: bugs 9→8 (−) and onboarding 10→8 (+).
        - **9. Bug reports per account, monthly:** 2.06, target 1.4. That's 30% off December's 2.04, rounded.
        - **10. Onboarding completed within 14 days:** 57.8%, target 75%.

The memo's figures add up: $36.4M + $9.5M + $6.5M − $2.4M = $50M.

**Worth knowing before you approve**
- **Every target except satisfaction is well off pace.** At six months, none of them has moved more than about a third of the way to its target. The renewal rate is flat at 87%, bug reports per account are rising, and churned ARR is going up, not down.
- **The customer success calls driver (11→3) may be biased.** If the team calls the accounts it already expects to grow, those accounts would expand more anyway, so the test needs to allow for that.
- **The onboarding experiment isn't a separate node.** The guided-flow test (May to August) can be read through node 10 using the data's onboarding-flow and experiment fields.
