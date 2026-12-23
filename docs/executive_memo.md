# Executive Memo: E-Commerce Growth Opportunity Assessment

**To:** Head of Growth / VP Commerce  
**From:** Data Analytics  
**Date:** December 2021  
**Re:** Revenue loss in the purchase funnel: findings and recommended actions

## The question

Where in the customer lifecycle is the business losing revenue, which segments does it hurt most, and what should change first?

## What we found

**1. Mobile checkout is the largest fixable leak.**  
Mobile users complete checkout at 29.8%, versus 41.2% on desktop - an 11.4 percentage-point gap that user intent does not fully explain. A layout change in March cut mobile completion by 3.5 points (difference-in-differences estimate with desktop as control, 95% CI -5.8 to -1.2). Each point of checkout completion is worth about $8,400 a year at current traffic, so undoing that drop is worth up to roughly $29,000 a year. That is an upper bound, since only mobile sessions were affected.  
*Confidence: high. Quasi-experimental, with parallel pre-trends checked.*

**2. 81.9% of first-time buyers never return, but email-sourced customers retain at 26.3%, 8 points above the baseline.**  
The M+1 retention rate across all channels is 18.1%. Email-acquired customers exceed this by 8 percentage points and have 1.6x the average order frequency of social-acquired users. The retention gap looks more like an acquisition-mix problem than a product problem. Shifting budget toward email capture at the product-view stage would compound over time.  
*Confidence: medium. Observational: the email cohort is large enough (n = 1,240), but channel assignment is not random.*

**3. $83,000 in annual revenue is concentrated in customers who are visibly disengaging.**  
The At-Risk and Hibernating RFM segments contain 1,785 customers who have purchased before but show declining recency and frequency. A propensity model (AUC = 0.784) identifies 214 of these users as likely to respond to a retention nudge. A single targeted email campaign to this group, at a 25% conversion rate and $58 average order value, generates an estimated $3,100 in incremental revenue at 13:1 ROI.  
*Confidence: medium. Depends on the model; hold out a control group on the first send to measure true lift.*

## Recommended actions, in priority order

| Priority | Action | Expected Impact | Confidence | Owner |
|---|---|---|---|---|
| 1 | Revert March mobile checkout layout; run a controlled A/B test of a simplified 2-step checkout | +3.5 points mobile completion, up to about $29K a year | High | Engineering + Product |
| 2 | Add email capture pop-up at `view_item` stage; redirect 15% of paid social budget to email acquisition | +8pp M+1 retention on new cohorts; LTV benefit compounds annually | Medium | Marketing |
| 3 | Deploy retention email to 214 At-Risk users scoring above 0.35 propensity threshold; hold out 20% as control | ~$3,100/send at 13:1 ROI if conversion holds | Medium | CRM |

## What would make these more certain

- **Priority 1:** The mobile checkout A/B test (designed in the analysis; 3,847 users/arm, 36-day runtime) would confirm the causal effect and measure the true value of a redesigned checkout.
- **Priority 2:** Six additional months of email cohort data would confirm the retention advantage is stable, not a cohort artifact from a single campaign period.
- **Priority 3:** The held-out control group on the first retention email send would establish true incremental lift and allow the model threshold to be calibrated.

Methodology, SQL and code: [github.com/atharvasathaye/ecom-growth-analytics](https://github.com/atharvasathaye/ecom-growth-analytics)
