"""Out-of-time diagnostics and assumption-driven PD sensitivity.

Diagnostics may use held-out outcomes for interpretation only. Sensitivity
does not take held-out outcomes or return a fitted model.
"""
import numpy as np
import pandas as pd
from scipy.optimize import brentq, minimize
from scipy.special import expit

from .comparison import Policy
from .model import logit
from .policy import apply_policy, totals

ODDS_GRID = (1., 1.10, 1.25, 1.50, 2.)


def diagnostics(predictions, cal_observed):
    out = []
    for model, rows in predictions.groupby('model', sort=False):
        p = rows.pd.to_numpy(float)
        y = rows.observed.to_numpy(float)
        lp = logit(p)
        x = np.column_stack((np.ones(len(y)), lp))
        gap = brentq(lambda a: np.mean(expit(lp+a))-y.mean(), -60, 60)
        def objective(beta):
            z = x @ beta
            return float(np.logaddexp(0, z).sum() - y @ z), x.T @ (expit(z)-y)
        fit = minimize(objective, [0., 1.], jac=True, method='BFGS')
        gradient_small = np.max(np.abs(fit.jac)) < 1e-4
        out.append({
            'model': model, 'calibration_observed': float(cal_observed),
            'test_observed': y.mean(), 'test_mean_pd': p.mean(),
            'observed_minus_predicted': y.mean()-p.mean(),
            'calibration_in_large_log_odds': gap,
            'calibration_slope': float(fit.x[1]) if (fit.success or gradient_small) and np.ptp(lp) > 1e-8 and abs(fit.x[1]) < 1000 else np.nan,
        })
    return pd.DataFrame(out)


def shift_odds(pd_values, multiplier):
    p = np.asarray(pd_values, float)
    if not np.isfinite(p).all() or (p<0).any() or (p>1).any():
        raise ValueError('Input PDs must be finite and between zero and one.')
    if not np.isfinite(multiplier) or multiplier < 1:
        raise ValueError('PD uplift must be a finite odds multiplier of at least one.')
    return p if multiplier == 1 else p * multiplier / (1 - p + p * multiplier)


def sensitivity(applicants, model, lgd, stress_odds, lgd_uplift, first: Policy, second: Policy,
                grid=ODDS_GRID):
    """Reapply unchanged thresholds under assumed higher PD; also price the original book."""
    result = []
    original = {}
    for label, cfg in [('A', first), ('B', second)]:
        original[label] = apply_policy(applicants, model, cfg.ceiling, lgd, stress_odds,
                                      lgd_uplift, cfg.segment, cfg.segment_ceiling).approved
    for factor in grid:
        shifted = applicants.assign(**{model: shift_odds(applicants[model], factor)})
        for label, cfg in [('A', first), ('B', second)]:
            decisions = apply_policy(shifted, model, cfg.ceiling, lgd, stress_odds,
                                     lgd_uplift, cfg.segment, cfg.segment_ceiling)
            t = totals(decisions)
            result.append({'policy': label,'pd_odds_multiplier':factor,'approvals':t['approved'],
                'approval_rate':t['rate'],'approved_ead_cop':t['ead'],'stress_loss_cop':t['stress'],
                'fixed_book_stress_loss_cop':decisions.loc[original[label],'el_stress'].sum()})
    return pd.DataFrame(result)
