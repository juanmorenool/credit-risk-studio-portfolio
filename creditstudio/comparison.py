"""Compare policy choices with the applicant pool and stress assumptions held fixed."""
from dataclasses import dataclass
import pandas as pd

from .policy import apply_policy, by_segment, totals


@dataclass(frozen=True)
class Policy:
    ceiling: float
    segment: str | None = None
    segment_ceiling: float | None = None


def compare(applicants, model, lgd, stress_odds, lgd_uplift, first, second):
    """Return an audit table, segment detail, and an exact stress-loss bridge."""
    summaries = []
    segments = []
    for label, cfg in [('A', first), ('B', second)]:
        decision = apply_policy(applicants, model, cfg.ceiling, lgd, stress_odds,
                                lgd_uplift, cfg.segment, cfg.segment_ceiling)
        t = totals(decision)
        summaries.append({
            'policy': label, 'applications': t['total'], 'approvals': t['approved'],
            'approval_rate': t['rate'], 'approved_ead_cop': t['ead'],
            'base_loss_cop': t['base'], 'stress_loss_cop': t['stress'],
            'stress_loss_rate': t['stress'] / t['ead'] if t['ead'] else None,
        })
        segments.append(by_segment(decision).assign(policy=label))
    a, b = summaries
    bridge = None
    if a['approved_ead_cop'] and b['approved_ead_cop']:
        exposure = (b['approved_ead_cop'] - a['approved_ead_cop']) * a['stress_loss_rate']
        rate = b['approved_ead_cop'] * (b['stress_loss_rate'] - a['stress_loss_rate'])
        reverse_exposure = (b['approved_ead_cop'] - a['approved_ead_cop']) * b['stress_loss_rate']
        reverse_rate = a['approved_ead_cop'] * (b['stress_loss_rate'] - a['stress_loss_rate'])
        bridge = {'exposure_effect_cop': exposure, 'loss_rate_effect_cop': rate,
                  'b_reference_exposure_cop':reverse_exposure,'b_reference_loss_rate_cop':reverse_rate,
                  'symmetric_exposure_cop':(exposure+reverse_exposure)/2,
                  'symmetric_loss_rate_cop':(rate+reverse_rate)/2,
                  'net_cop': b['stress_loss_cop'] - a['stress_loss_cop']}
    return pd.DataFrame(summaries), pd.concat(segments, ignore_index=True), bridge


def incremental(applicants, model, lgd, stress_odds, lgd_uplift, first, second):
    """Profile both switching directions, even when the policies are not nested."""
    a, b = (apply_policy(applicants, model, p.ceiling, lgd, stress_odds, lgd_uplift,
                         p.segment, p.segment_ceiling) for p in (first, second))
    tagged = a.assign(change='Unchanged')
    tagged.loc[~a.approved & b.approved,'change'] = 'B only'
    tagged.loc[a.approved & ~b.approved,'change'] = 'A only'

    def describe(group):
        n = len(group)
        exp = float(group.ead_cop.sum())
        base = float(group.el_base.sum())
        stress = float(group.el_stress.sum())
        return dict(applications=n, exposure_cop=exp, base_loss_cop=base, stress_loss_cop=stress,
                    average_base_pd=float(group.pd_base.mean()) if n else None,
                    stress_loss_per_peso=stress/exp if exp else None)

    switches = tagged[tagged.change.ne('Unchanged')]
    summary = pd.DataFrame([dict(change=name, **describe(switches[switches.change.eq(name)]))
                            for name in ('B only','A only')])
    segments = pd.DataFrame([dict(change=change,segment=segment,**describe(group))
                             for (change,segment),group in switches.groupby(['change','segment'])],
                            columns=['change','segment',*describe(switches).keys()])
    return summary, segments
