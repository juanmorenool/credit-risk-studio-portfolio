"""Fictional loan vintages and a distinct prospective application pool."""
import numpy as np
import pandas as pd
from .products import OUTCOME, PRODUCTS, validate

AS_OF = pd.Timestamp('2026-06-01')
DEMO_MONTH = pd.Timestamp('2026-07-01')
SEED = 90426

def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x,-30,30)))

def _applications(n, origins, rng, prefix):
    income=np.clip(rng.lognormal(np.log(3.6e6),.53,n),1.3e6,21e6)
    debt=np.clip(rng.beta(2.6,5.,n)*.96+.05,.03,.95)
    term=rng.choice([18,24,36,48],n,p=[.15,.34,.37,.14])
    principal=np.clip(income*rng.lognormal(np.log(2.1),.57,n),.8e6,43e6)
    history=np.clip(rng.gamma(2.4,20,n),1,230).astype(int)
    prior=np.clip(rng.poisson(.12+.9*debt,n),0,5).astype(int)
    volatility=rng.beta(2,5,n)
    segment=np.where(debt>=.50,'High debt burden',np.where(prior>=1,'Prior delinquency','Lower-risk profile'))
    return pd.DataFrame({'account_id':[f'{prefix}-{i:05}' for i in range(n)],'origin_month':origins,
        'monthly_income_cop':np.round(income/1e4)*1e4,'principal_cop':np.round(principal/1e4)*1e4,
        'term_months':term,'debt_service_ratio':debt.round(4),'prior_30dpd':prior,
        'credit_history_months':history,'income_volatility':volatility.round(4),'segment':segment})

def demo(seed=SEED, per_month=210):
    rng=np.random.default_rng(seed)
    months=pd.date_range('2019-01-01',AS_OF,freq='MS')
    origins=pd.DatetimeIndex(np.repeat(months.to_numpy(),per_month))
    hist=_applications(len(origins),origins,rng,'L')
    ix=hist.debt_service_ratio.to_numpy()
    pay=hist.principal_cop/hist.monthly_income_cop
    recent=(origins>=pd.Timestamp('2025-01-01')).astype(float)
    stress=(origins.year==2020).astype(float)
    score=-3.8+3.9*ix+.43*hist.prior_30dpd+.15*pay-.008*hist.credit_history_months+.9*hist.income_volatility
    score+=.85*(ix>.52)*(hist.prior_30dpd>0)+.38*stress+recent*(.12+.48*(ix>.5))
    early=rng.random(len(hist))<sigmoid(score)
    delay=rng.choice(np.arange(3,13),len(hist),p=[.055,.08,.11,.13,.12,.115,.105,.1,.095,.09])
    later=(~early)&(rng.random(len(hist))<(.015+.035*ix))
    delay=np.where(later,rng.integers(13,18,len(hist)),delay)
    obs=origins.to_period('M').asi8+delay<=AS_OF.to_period('M').ordinal
    dates=pd.PeriodIndex.from_ordinals(origins.to_period('M').asi8+delay,freq='M').to_timestamp()
    hist[OUTCOME]=pd.Series(dates).where((early|later)&obs)
    apps=_applications(2200,np.repeat(DEMO_MONTH,2200),rng,'A')
    return validate(hist,PRODUCTS['personal'],True), validate(apps,PRODUCTS['personal'])

def cohort_matrix(hist, cutoff, months_back=24, max_mob=12):
    """Cumulative share ever 90+ by months on book; no values past cutoff."""
    cutoff=pd.Timestamp(cutoff).to_period('M')
    orig=hist.origin_month.dt.to_period('M')
    ev=hist[OUTCOME].dt.to_period('M')
    event_age=ev.astype('int64').where(ev.notna()).sub(orig.astype('int64'))
    selected=orig.ge(cutoff-(months_back-1)) & orig.le(cutoff)
    d=pd.DataFrame({'cohort':orig.astype(str),'age':event_age})[selected]
    records=[]
    for c,g in d.groupby('cohort',sort=True):
        limit=min(max_mob,cutoff.ordinal-pd.Period(c,'M').ordinal)
        for mob in range(1,limit+1):
            events=int(g.age.le(mob).sum())
            records.append((c,mob,len(g),events,events/len(g)))
    return pd.DataFrame(records,columns=['cohort','mob','n','defaults','rate'])

def historical_summary(hist, cutoff):
    cutoff=pd.Timestamp(cutoff).to_period('M')
    o=hist.origin_month.dt.to_period('M'); e=hist[OUTCOME].dt.to_period('M')
    eligible=o.le(cutoff-12); known=e.notna() & e.le(cutoff)
    default12=known & (e.astype('int64')-o.astype('int64')).le(12)
    last=o.ge(cutoff-5)&o.le(cutoff)
    return {'all':int(o.le(cutoff).sum()),'eligible':int(eligible.sum()),
            'observed_rate':float(default12[eligible].mean()) if eligible.any() else np.nan,
            'recent':int(last.sum())}
