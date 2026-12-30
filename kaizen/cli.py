import argparse
import json
import pathlib
import sys

REQUIRED = ('scope', 'authorization', 'base_sha', 'head_sha', 'tests', 'regression', 'rollback', 'evidence')

def validate(report):
    failures = []
    for key in REQUIRED:
        if key not in report or report[key] in (None, '', [], {}):
            failures.append(f'missing:{key}')
    if report.get('authorization') is not True:
        failures.append('authorization:not-approved')
    for key in ('tests', 'regression'):
        value = report.get(key)
        if not isinstance(value, dict) or value.get('status') not in ('passed', 'not_applicable'):
            failures.append(f'{key}:not-passed')
        elif value.get('status') == 'not_applicable' and not value.get('reason'):
            failures.append(f'{key}:missing-na-reason')
    if not isinstance(report.get('evidence'), list) or not report.get('evidence'):
        failures.append('evidence:empty')
    if report.get('risk') == 'critical' and report.get('independent_review') is not True:
        failures.append('critical:independent-review-required')
    if report.get('release') is True and report.get('release_approval') is not True:
        failures.append('release:approval-required')
    return sorted(set(failures))

def main(argv=None):
    parser = argparse.ArgumentParser(description='Kaizen Universal quality gate')
    parser.add_argument('report', type=pathlib.Path, help='JSON evidence report')
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding='utf-8'))
        if not isinstance(report, dict):
            raise ValueError('report must be an object')
    except (OSError, ValueError) as exc:
        print(json.dumps({'status': 'BLOCK', 'errors': [str(exc)]}))
        return 2
    errors = validate(report)
    print(json.dumps({'status': 'BLOCK' if errors else 'PASS', 'errors': errors}, ensure_ascii=False))
    return 1 if errors else 0

if __name__ == '__main__':
    sys.exit(main())
