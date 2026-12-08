"""Versioned input and exposure contracts for the three products."""
from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class Product:
    key: str
    title: str
    predictors: tuple[str, ...]
    exposure_columns: tuple[str, ...]
    lgd: float
    ead_rule: str
    ccf: float = 0.
    @property
    def columns(self):
        features = (*self.predictors, *self.exposure_columns)
        return ('account_id', 'origin_month', *dict.fromkeys(features))
    def exposure(self, x):
        if self.ead_rule == 'principal':
            return x['principal_cop'].to_numpy(float)  # conservative origination EAD proxy
        used, limit = x['drawn_cop'].to_numpy(float), x['limit_cop'].to_numpy(float)
        return used + self.ccf * (limit - used)

def load_contracts(path=None):
    path = path or Path(__file__).with_name('product_contracts.json')
    spec = json.loads(Path(path).read_text(encoding='utf-8'))
    if spec.get('schema_version') != 1:
        raise ValueError('Unsupported product contract schema.')
    profiles = {}
    for key, row in spec['products'].items():
        p = Product(key=key, title=row['title'],
                    predictors=tuple(row['predictors']), exposure_columns=tuple(row['exposure_columns']),
                    lgd=float(row['lgd']), ead_rule=row['ead_rule'], ccf=float(row.get('ccf', 0)))
        expected = {'principal': ('principal_cop',), 'revolver': ('drawn_cop', 'limit_cop')}
        if p.ead_rule not in expected or p.exposure_columns != expected[p.ead_rule] or not (0 <= p.lgd <= 1 and 0 <= p.ccf <= 1):
            raise ValueError(f'Invalid product exposure contract: {key}')
        profiles[key] = p
    return profiles

PRODUCTS = load_contracts()
OUTCOME = 'first_90dpd_month'

def validate(rows, product, historical=False):
    work = rows.copy()
    required = list(product.columns) + ([OUTCOME] if historical else [])
    missing = sorted(set(required)-set(work))
    if missing or work.empty:
        raise ValueError('Empty input or missing columns: '+', '.join(missing))
    if work.account_id.isna().any() or work.account_id.astype(str).str.strip().eq('').any() or work.account_id.duplicated().any():
        raise ValueError('account_id must be present and unique.')
    if work.origin_month.isna().any():
        raise ValueError('origin_month cannot be blank.')
    for key in ['origin_month'] + ([OUTCOME] if historical else []):
        value = work[key].replace(r'^\s*$',np.nan,regex=True)
        dt = pd.to_datetime(value, errors='coerce', format='mixed')
        if (value.notna() & dt.isna()).any() or (key=='origin_month' and dt.isna().any()):
            raise ValueError(f'Invalid date in {key}; use YYYY-MM or ISO date.')
        work[key] = dt.dt.to_period('M').dt.to_timestamp()
    for key in set(product.columns)-{'account_id','origin_month'}:
        vals=pd.to_numeric(work[key],errors='coerce')
        if not np.isfinite(vals).all() or (vals<0).any():
            raise ValueError(f'{key} must contain finite non-negative numbers.')
        work[key] = vals
    for key in ('principal_cop','limit_cop','term_months','monthly_income_cop','monthly_revenue_cop'):
        if key in product.columns and (work[key]<=0).any():
            raise ValueError(f'{key} must be positive.')
    for key in ('term_months','prior_30dpd','credit_history_months','business_age_months'):
        if key in product.columns and (work[key]%1 != 0).any():
            raise ValueError(f'{key} must contain whole numbers.')
    if product.ead_rule=='revolver' and (work.drawn_cop>work.limit_cop).any():
        raise ValueError('drawn_cop must not exceed limit_cop.')
    if historical and (work[OUTCOME]<work.origin_month).any():
        raise ValueError('A 90+ event cannot occur before origination.')
    return work
