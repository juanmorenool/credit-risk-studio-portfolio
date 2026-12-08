"""Scenario and policy mechanics independent of the UI."""
import numpy as np
import pandas as pd
from .model import logit, sigmoid

def apply_policy(apps, model, base_threshold, lgd, stress_odds=1., lgd_uplift=0., targeted_segment=None, targeted_threshold=None):
    vals=[base_threshold,lgd,stress_odds,lgd_uplift]
    if not np.isfinite(vals).all() or not 0<=base_threshold<=1 or not 0<=lgd<=1 or stress_odds<1 or not 0<=lgd_uplift<=1:
        raise ValueError('Invalid scenario or policy inputs.')
    if targeted_segment is not None and (targeted_threshold is None or not 0<=targeted_threshold<=base_threshold):
        raise ValueError('Targeted ceiling must be between zero and the general ceiling.')
    p=apps[model].to_numpy(float); ead=apps.ead_cop.to_numpy(float)
    if not np.isfinite(p).all() or (p<0).any() or (p>1).any() or not np.isfinite(ead).all() or (ead<0).any():
        raise ValueError('PD must be a finite probability and EAD must be non-negative.')
    thresholds=np.full(len(apps),base_threshold,float)
    if targeted_segment is not None:
        thresholds[apps.segment.eq(targeted_segment).to_numpy()]=targeted_threshold
    accept=p<=thresholds
    pd_stress=p.copy() if stress_odds==1 else sigmoid(logit(p)+np.log(stress_odds))
    pd_stress=np.where((p==0)|(p==1),p,pd_stress)
    return pd.DataFrame({'account_id':apps.account_id.to_numpy(),'segment':apps.segment.to_numpy(),'approved':accept,
        'pd_base':p,'pd_stress':pd_stress,'ead_cop':ead,'el_base':p*lgd*ead,'el_stress':pd_stress*min(1,lgd+lgd_uplift)*ead})

def totals(r):
    s=r[r.approved]
    return {'total':len(r),'approved':len(s),'rate':len(s)/len(r) if len(r) else 0.,
            'ead':s.ead_cop.sum(),'base':s.el_base.sum(),'stress':s.el_stress.sum(),
            'avg_pd':s.pd_base.mean() if len(s) else 0.}

def by_segment(r):
    work=r.assign(approved_exposure=r.ead_cop.where(r.approved,0),
        base=r.el_base.where(r.approved,0),stress=r.el_stress.where(r.approved,0))
    g=work.groupby('segment',as_index=False).agg(applications=('approved','size'),approved=('approved','sum'),
               approved_ead=('approved_exposure','sum'),base_el=('base','sum'),stress_el=('stress','sum'))
    return g.assign(approval_rate=g.approved/g.applications,stress_increment=g.stress_el-g.base_el)
