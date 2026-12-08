# Model card | 12-month delinquency probability

**Intended use:** reproduce and discuss the mechanics of model validation and credit-policy sensitivity. **Prohibited inference:** that this model can price, approve or decline real credit, estimate an actual lender's loss or satisfy accounting/capital rules.

## Outcome and estimation

First observed 90+ DPD within 12 calendar months of origination. Feature inputs are frozen at decision time. Logistic regression with standardization is the baseline; shallow histogram gradient boosting is the challenger. Each raw PD is sigmoid-calibrated on a separate chronological sample. The test sample is not used for model fitting, calibration or hyperparameter selection.

| Window | First vintage | Last vintage | Rows |
|---|---|---|---:|
| Training | 2019-01 | 2021-09 | 6,930 |
| Calibration | 2022-10 | 2023-06 | 1,890 |
| Test | 2024-07 | 2025-06 | 2,520 |

The gaps keep each prior window's 12-month outcomes observable before the next window starts. Originations that cannot mature by cutoff are excluded from model fit and test. Portfolio charts show observable ages separately.

## Observed evidence

The generated [benchmark](evidence/summary.json) includes AUC (ranking), average precision (precision–recall summary), Brier (probability error), mean PD and observed event rate. The calibration plot uses ten equal-count score groups per model; compare the aggregate rates as well as local gaps. On this run both models underpredict average observed PD: **17.97% / 18.12% predicted vs. 20.67% observed**. That gap matters even when rank metrics look similar.

Logistic is the default for transparency and comparable performance, not because a statistical superiority test was conducted. Scores and subgroup results on synthetic data do not validate real-world stability or fairness. No rejected historic applications are inferred; what-if policies use a separate fictional pool.

## Decision and stress

Policy acceptance uses **base PD**. Both sides of a comparison use the same pool, model, stress multiplier and LGD. Stress multiplies *odds*, not probability, and may increase LGD. Expected loss is an illustrative sum of `PD × LGD × EAD` over accepted applications; EAD is a decision-time proxy, there is no discounting, and there is no lifetime staging or profit forecast.

## What would change before production?

Require consented and representative data; individual censoring; observed exposure and recovery histories; independently justified target and cutoff; temporal/back-book stability and uncertainty estimates; validation of calibration and material subgroups; exposure/recovery model validation; economics and risk appetite; independent model governance and legal review.

## V2.1: quantify the level error without fitting to test

The validation view reports calibration-in-the-large (fit a held-out log-odds intercept with slope fixed at one) and a free-slope diagnostic fit to held-out labels. An ideal intercept is zero and ideal slope is one. In this simulation, logistic intercept is about **+0.200** and free slope **1.095**; the corresponding boosting values are **+0.192** and **1.024**. These are retrospective diagnostics only. No fitted test intercept or slope enters applicant decisions or test metrics.

Sensitivity changes odds by a user-visible multiplier picked from a fixed hypothetical grid. It can expose the practical consequences of absolute PD cutoffs without representing a calibrated forecast. See the [evidence CSV](evidence/pd-sensitivity.csv).
