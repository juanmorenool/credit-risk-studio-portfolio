"""Small fictional CSV scenarios generated only while tests run."""
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd

from creditstudio.data import demo
from creditstudio.products import OUTCOME, PRODUCTS


@dataclass(frozen=True)
class Case:
    product: str
    seed: int
    loans_per_month: int
    applications: int


CASES = (
    Case('personal', 71013, 60, 803),
    Case('card', 28519, 55, 611),
    Case('sme', 49607, 50, 467),
)


def frames(case):
    history, applications = demo(seed=case.seed, per_month=case.loans_per_month)
    applications = applications.iloc[:case.applications].copy()
    rng = np.random.default_rng(case.seed + 101)
    # Keep workload outcomes from the fictional generator; change input
    # distributions to exercise scoring, validation and exposure contracts.
    if case.product == 'personal':
        stressed = applications.index[::3]
        applications.loc[stressed, 'debt_service_ratio'] = np.minimum(
            .92, applications.loc[stressed, 'debt_service_ratio'] + .22)
        applications.loc[stressed, 'prior_30dpd'] += 1
    elif case.product == 'card':
        for frame, a, b in [(history, 2., 3.5), (applications, 5., 1.8)]:
            frame['limit_cop'] = (frame.principal_cop*.85).round(0)
            frame['drawn_cop'] = (frame.limit_cop*rng.beta(a, b, len(frame))).round(0)
    else:
        for frame, shift in [(history, 1.), (applications, .67)]:
            frame['monthly_revenue_cop'] = (frame.monthly_income_cop*rng.uniform(4, 9, len(frame))).round(0)
            frame['debt_service_coverage'] = (shift/(.28+frame.debt_service_ratio)).round(4)
            frame['business_age_months'] = frame.credit_history_months + rng.integers(6, 30, len(frame))
    p = PRODUCTS[case.product]
    return p, history[[*p.columns, OUTCOME]], applications[list(p.columns)]


def csv_roundtrip(frame):
    return pd.read_csv(StringIO(frame.to_csv(index=False)), dtype={'account_id': str})

def main():
    """Write fictional test inputs on demand, never overwriting existing files."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('local-data/synthetic-scenarios'))
    target = parser.parse_args().output
    paths = [target/f'{case.product}_{kind}.csv' for case in CASES for kind in ('history', 'applications')]
    if any(path.exists() for path in paths):
        parser.error('An output file already exists. Choose a new folder.')
    target.mkdir(parents=True, exist_ok=True)
    for case in CASES:
        _, history, applications = frames(case)
        history.to_csv(target/f'{case.product}_history.csv', index=False, mode='x')
        applications.to_csv(target/f'{case.product}_applications.csv', index=False, mode='x')
    print(f'Generated {len(paths)} fictional CSVs in {target}.')


if __name__ == '__main__':
    main()
