"""Generate reviewer evidence from a fixed demo seed without running Streamlit."""
import argparse
import json
from pathlib import Path

from .comparison import Policy, compare, incremental
from .calibration import diagnostics, sensitivity
from .data import AS_OF, DEMO_MONTH, SEED, demo, historical_summary
from .model import MODELS, calibration_points, score
from .products import PRODUCTS


def report():
    product = PRODUCTS['personal']
    history, applications = demo()
    scored, metrics, points, windows = score(product, history, applications, AS_OF)
    first, second = Policy(.12), Policy(.18, 'High debt burden', .12)
    args = (scored, MODELS[0], product.lgd, 1.6, .10, first, second)
    comparison, segments, bridge = compare(*args)
    incremental_summary, incremental_segments = incremental(*args)
    observed_cal = windows.loc[windows.Window.eq('Calibration'), 'Observed default rate'].iloc[0]
    diag = diagnostics(points, observed_cal)
    stress_checks = sensitivity(*args)
    exports = {
        'scenario-by-segment.csv': segments,
        'calibration-diagnostics.csv': diag,
        'calibration-deciles.csv': calibration_points(points),
        'incremental-approvals.csv': incremental_summary,
        'incremental-by-segment.csv': incremental_segments,
        'pd-sensitivity.csv': stress_checks,
    }
    return {
        'scope': 'synthetic educational demo, not production or IFRS 9',
        'seed': SEED, 'currency': 'COP', 'cutoff_month': AS_OF.strftime('%Y-%m'),
        'applicant_month': DEMO_MONTH.strftime('%Y-%m'),
        'history': historical_summary(history, AS_OF),
        'model': MODELS[0], 'odds_multiplier': 1.6, 'base_lgd': product.lgd, 'adverse_lgd': product.lgd + .10,
        'policy': {'A': {'ceiling': .12}, 'B': {'ceiling': .18, 'segment': 'High debt burden', 'segment_ceiling': .12}},
        'windows': windows.round(8).to_dict(orient='records'),
        'metrics': metrics.round(8).to_dict(orient='records'),
        'comparison': comparison.round(6).to_dict(orient='records'),
        'base_pd_sensitivity_odds_grid': sorted(stress_checks.pd_odds_multiplier.unique().tolist()),
        'loss_bridge_cop': {key: round(float(value),2) for key,value in bridge.items()},
    }, exports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('audit-output'))
    args = parser.parse_args()
    evidence, exports = report()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/'summary.json').write_text(json.dumps(evidence, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    for filename, table in exports.items():
        table.to_csv(args.output/filename, index=False, float_format='%.6f')
    print(f'Evidence generated: {args.output}')


if __name__ == '__main__':
    main()
