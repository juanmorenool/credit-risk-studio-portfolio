"""Leakage-aware model development and out-of-time evaluation."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .products import OUTCOME, validate

MODELS=('Logistic regression','Gradient boosting')

def mature_labels(rows, cutoff):
    cutoff=pd.Timestamp(cutoff).to_period('M')
    o=rows.origin_month.dt.to_period('M')
    e=rows[OUTCOME].dt.to_period('M')
    age=e.astype('int64')-o.astype('int64')
    mature=rows.loc[o.le(cutoff-12)].copy()
    y=(e.notna()&e.le(cutoff)&age.ge(0)&age.le(12)).astype(int)
    return mature.assign(default_12m=y.loc[mature.index])

def time_splits(mature):
    periods=mature.origin_month.dt.to_period('M')
    end=periods.max()
    if pd.isna(end):
        raise ValueError('No originations with a full 12-month observation window.')
    test_start=end-11
    cal_end=test_start-13  # last outcome window ends before next group opens
    cal_start=cal_end-8
    train_end=cal_start-13
    result={'Train':mature.loc[periods.le(train_end)],'Calibration':mature.loc[periods.between(cal_start,cal_end)],
            'Test':mature.loc[periods.between(test_start,end)]}
    for label, f in result.items():
        if len(f)<50 or f.default_12m.nunique()!=2:
            raise ValueError(f'{label} needs at least 50 rows and both outcomes. Provide a longer and better-covered series.')
    return result

def logit(p):
    p=np.clip(np.asarray(p,float),1e-6,1-1e-6)
    return np.log(p/(1-p))
def sigmoid(s):
    return 1/(1+np.exp(-np.clip(s,-50,50)))
def predict(base, calibrator, x):
    return calibrator.predict_proba(logit(base.predict_proba(x)[:,1]).reshape(-1,1))[:,1]

def score(product, hist, apps, cutoff):
    cutoff=pd.Timestamp(cutoff).to_period('M').to_timestamp()
    h=validate(hist,product,True)
    a=validate(apps,product)
    if a.origin_month.le(cutoff).any():
        raise ValueError('Applicant decision months must be after the historical cutoff.')
    if h.account_id.astype(str).isin(a.account_id.astype(str)).any():
        raise ValueError('Applicant and historical account IDs must not overlap.')
    if h.origin_month.gt(cutoff).any():
        raise ValueError('Historical originations must not be after the cutoff.')
    cohorts=time_splits(mature_labels(h,cutoff))
    tr,ca,te=(cohorts[k] for k in ('Train','Calibration','Test'))
    xs=list(product.predictors)
    candidates={MODELS[0]:make_pipeline(StandardScaler(),LogisticRegression(max_iter=1500,random_state=13)),
                MODELS[1]:HistGradientBoostingClassifier(max_iter=90,max_depth=3,learning_rate=.065,l2_regularization=3.,early_stopping=False,random_state=13)}
    out=a.copy()
    out['ead_cop']=product.exposure(a)
    if 'segment' not in out:
        out['segment']=np.where(out.debt_service_ratio>=.5,'High debt burden',
                    np.where(out.prior_30dpd>=1,'Prior delinquency','Lower-risk profile'))
    else:
        out['segment']=out.segment.fillna('Unclassified').astype(str)
    summary=[]; predictions=[]
    for key, base in candidates.items():
        base.fit(tr[xs],tr.default_12m)
        calibration=LogisticRegression(C=10,random_state=13)
        calibration.fit(logit(base.predict_proba(ca[xs])[:,1]).reshape(-1,1),ca.default_12m)
        prob=predict(base,calibration,te[xs]); y=te.default_12m
        out[key]=predict(base,calibration,a[xs])
        summary.append({'Model':key,'ROC AUC':roc_auc_score(y,prob),'Average precision':average_precision_score(y,prob),
                        'Brier score':brier_score_loss(y,prob),'Mean predicted PD':float(prob.mean()),'Observed default rate':float(y.mean())})
        predictions.append(pd.DataFrame({'model':key,'pd':prob,'observed':y.to_numpy()}))
    split_summary=pd.DataFrame([{'Window':k,'First cohort':v.origin_month.min().strftime('%Y-%m'),
        'Last cohort':v.origin_month.max().strftime('%Y-%m'),'Loans':len(v),'Observed default rate':v.default_12m.mean()}
        for k,v in cohorts.items()])
    return out,pd.DataFrame(summary),pd.concat(predictions,ignore_index=True),split_summary

def calibration_points(predictions):
    parts=[]
    for model,f in predictions.groupby('model'):
        f=f.sort_values('pd').assign(bin=np.floor(np.arange(len(f))*10/len(f)).astype(int))
        g=f.groupby('bin',as_index=False).agg(predicted=('pd','mean'),observed=('observed','mean'),n=('observed','size'))
        parts.append(g.assign(model=model))
    return pd.concat(parts,ignore_index=True)
