"""Compare regenerated evidence with the reviewed demo baseline."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

# Exact identifiers, row order, shapes and integers. Float tolerance covers
# serialization and BLAS drift, not differences in decisions or counts.
MONEY_FIELDS = {'approved_ead', 'base_el', 'stress_el', 'stress_increment'}
COP_TOLERANCE = Decimal('1')
CSV_NUM_TOLERANCE = Decimal('0.000001')
JSON_NUM_TOLERANCE = Decimal('0.0000001')


def fail(location, reason):
    raise ValueError(f'{location}: {reason}')


def tolerance(field, default):
    return COP_TOLERANCE if field.endswith('_cop') or field in MONEY_FIELDS else default


def check_value(expected, actual, location, field=''):
    if type(expected) is not type(actual):
        fail(location, 'type changed')
    if isinstance(expected, dict):
        if expected.keys() != actual.keys():
            fail(location, 'keys changed')
        for key in expected:
            check_value(expected[key], actual[key], f'{location}.{key}', key)
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            fail(location, 'item count changed')
        for index, (left, right) in enumerate(zip(expected, actual)):
            check_value(left, right, f'{location}[{index}]', field)
    elif isinstance(expected, Decimal) or isinstance(actual, Decimal):
        x, y = Decimal(expected), Decimal(actual)
        if not x.is_finite() or not y.is_finite() or abs(x - y) > tolerance(field, JSON_NUM_TOLERANCE):
            fail(location, f'{expected} differs from {actual}')
    elif expected != actual:
        fail(location, f'{expected!r} differs from {actual!r}')


def check_cell(expected, actual, location, field):
    if expected == actual:
        return
    # Counts, blanks, labels and integer fields must match exactly. Only
    # decimal tokens emitted by the evidence writer are eligible for tolerance.
    if '.' in expected and '.' in actual:
        try:
            x, y = Decimal(expected), Decimal(actual)
            if x.is_finite() and y.is_finite() and abs(x - y) <= tolerance(field, CSV_NUM_TOLERANCE):
                return
        except InvalidOperation:
            pass
    fail(location, f'{expected!r} differs from {actual!r}')


def check_csv(expected, actual):
    with expected.open(newline='', encoding='utf-8') as src, actual.open(newline='', encoding='utf-8') as dst:
        left, right = list(csv.reader(src)), list(csv.reader(dst))
    if not left or not right or left[0] != right[0]:
        fail(expected.name, 'CSV header changed')
    if len(left) != len(right):
        fail(expected.name, 'CSV row count changed')
    for line, (a, b) in enumerate(zip(left[1:], right[1:]), start=2):
        if len(a) != len(left[0]) or len(b) != len(left[0]):
            fail(f'{expected.name}:{line}', 'CSV row width changed')
        for field, x, y in zip(left[0], a, b):
            check_cell(x, y, f'{expected.name}:{line}:{field}', field)


def check_evidence(expected, actual):
    names = {p.name for p in expected.iterdir() if p.is_file()}
    if not names or names != {p.name for p in actual.iterdir() if p.is_file()}:
        fail('evidence', 'file set changed')
    for name in sorted(names):
        a, b = expected / name, actual / name
        if a.suffix == '.json':
            read = lambda p: json.loads(p.read_text(encoding='utf-8'), parse_float=Decimal)
            check_value(read(a), read(b), name)
        elif a.suffix == '.csv':
            check_csv(a, b)
        else:
            fail(name, 'unexpected evidence file type')
    return len(names)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected', type=Path, default=Path('docs/evidence'))
    parser.add_argument('--actual', type=Path, default=Path('audit-output'))
    args = parser.parse_args()
    try:
        count = check_evidence(args.expected, args.actual)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'Evidence check failed: {exc}\n')
    print(f'Verified {count} regenerated evidence files.')


if __name__ == '__main__':
    main()
