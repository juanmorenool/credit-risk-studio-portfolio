# Design decisions

**Separate monitoring from approval.** Monitoring uses historical booked loans and comparable months on book. Approved applicants are drawn from a separate simulated prospective cohort. The historical vintage chart motivates discussion, but it is not evidence that a proposed threshold will fix historical delinquency.

**Prefer a chronological, embargoed evaluation.** Random cross-validation would mix vintages and mislead a decision-time interpretation. Training and calibration outcomes must be observable before their successor windows begin. We trade some sample size for a clearer audit trail.

**Keep stress separate from selection.** Policy decisions use base PD; stress measures the loss sensitivity of the selected book. Re-selecting on stressed PD would answer a different question and confound the comparison.

**Bridge total loss into volume and rate.** If policy A has exposure EADₐ and stress loss rate rₐ, and B has EADᵦ and rᵦ, then:

```text
Stress EL(B) − Stress EL(A)
= (EADᵦ − EADₐ) × rₐ + EADᵦ × (rᵦ − rₐ)
```

The decomposition uses policy A as a reference; switching references reallocates the components even though the total difference stays fixed. Suppress the rate bridge when either book has no exposure. This is a descriptive identity, not a causal attribution.

**Generalize contracts, not trained models.** A card has an undrawn line and a term loan does not. Keep product exposure rules, data and model calibration explicit rather than hiding a generic assumption in the dashboard.

## V2.1 extensions

**Keep odds sensitivity separate from out-of-time diagnostics.** Report the held-out gap, intercept and slope for interpretation. Never plug the estimated test intercept into the model. The sensitivity grid changes candidate PD odds independently of test outcomes. It reports both reapplying fixed cutoffs to a changed score and revaluing the originally selected applicants; the two cases can move total loss in opposite directions.

**Describe gross switching groups.** The net change may hide customers approved by A only and by B only. Report both groups and segment distributions. On the B-only group, stress EL / exposure is a loss-only hurdle, not a discounted net margin or a full profitability break-even.

**Provide both references.** Under B's loss rate, use `(EAD_B - EAD_A) × r_B` as the exposure effect and `EAD_A × (r_B - r_A)` as the rate effect. The symmetric bridge averages corresponding terms from the A- and B-reference bridges. All three sum to the same total before rounding.
