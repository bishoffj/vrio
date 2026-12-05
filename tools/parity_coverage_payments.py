"""Build the parity coverage list for payments and routing.

Denominator (docs/decisions.md, 2026-12-05): live form fields of the payment forms in
docs/inventory/generated/fields.csv, the route pipeline (doc 02 section 2.2: 5 override
paths and 12 steps), the outcome stages (doc 02 section 1) and the retry mechanisms
(doc 02 section 2.5 plus those found in review). Gateway library settings are added when
their labels are classified (execute batch).
Coverage: a field is covered when a row's Covers line names it after its form's label
("route `route_reattempt`, `route_reattempt_max`"); pipeline items, stages and mechanisms
are mapped to rows here, and every mapped row must exist.
Reads docs/parity/payments-and-routing.csv (run tools/parity_matrix_csv.py
payments-and-routing first). Writes docs/parity/payments-and-routing-coverage.csv.
Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/payments-and-routing.csv'
OUT = 'docs/parity/payments-and-routing-coverage.csv'

ROUTING = 'batch 3: route pipeline'
EXECUTE = 'batch 4: execute and classify'
MERCHANT = 'batch 5: merchant account settings'
ELIGIBILITY = 'batch 6: rulesets and BIN profiles'
ACTIONS = 'batch 7: staff payment actions and side effects'
DUNNING = 'batch 2 follow-up'
SWEEP = 'batch 8 sweep'

# Form label used in Covers lines -> (fields.csv function, planned batch).
FORMS = {
    'merchant': ('merchant', MERCHANT),
    'route': ('route', ROUTING),
    'route merchant': ('route_merchant', ROUTING),
    'dunning step': ('dunning_cycle', DUNNING),
    'dunning profile': ('dunning', DUNNING),
    'merchant group': ('merchant_group', ROUTING),
    'BIN profile entry': ('bin_profile_bin', ELIGIBILITY),
    'BIN profile': ('bin_profile', ELIGIBILITY),
    'ruleset': ('ruleset', ELIGIBILITY),
    'gateway response code': ('gateway_code', EXECUTE),
    'gateway': ('gateway', EXECUTE),
    'order 3DS record': ('order_3ds', EXECUTE),
}
AUDIT = {'created_by', 'modified_by', 'date_created', 'date_modified'}
# Fields named in Covers on purpose although no live form shows them (commented out).
NAMED_HIDDEN = {('route merchant', 'child_merchant_id')}

# Pipeline, stages and mechanisms: (kind, name) -> (rows that cover it, planned batch when not covered).
MAPPED = {
    ('override path', 'Capture of an earlier authorisation'): ('PAR-PAY-001', ''),
    ('override path', 'Merchant posted in the request'): ('PAR-PAY-001', ''),
    ('override path', 'Campaign fixed merchant'): ('PAR-PAY-001', ''),
    ('override path', 'Route posted in the request'): ('PAR-PAY-001', ''),
    ('override path', 'Campaign route'): ('PAR-PAY-001', ''),
    ('route step', '1 Max attempts per order on the route'): ('', ROUTING),
    ('route step', '2 Customer merchant groups'): ('', ROUTING),
    ('route step', '3 Reattempt restriction'): ('', ROUTING),
    ('route step', '4 Route BIN block per merchant'): ('', ROUTING),
    ('route step', '5 Item routing'): ('', ROUTING),
    ('route step', '6 Caps'): ('', ROUTING),
    ('route step', '7 Merchant group fallback'): ('', ROUTING),
    ('route step', '8 3DS rules'): ('', ROUTING),
    ('route step', '9 BIN priority'): ('', ROUTING),
    ('route step', '10 Priority'): ('', ROUTING),
    ('route step', '11 Connection priority (outside routing service)'): ('', ROUTING),
    ('route step', '12 Pick by route type'): ('', ROUTING),
    ('stage', 'Eligibility'): ('', ELIGIBILITY),
    ('stage', 'Route'): ('PAR-PAY-001, PAR-PAY-003', ''),
    ('stage', 'Execute'): ('', EXECUTE),
    ('stage', 'Classify'): ('', EXECUTE),
    ('stage', 'Decide'): ('PAR-PAY-005, PAR-PAY-006, PAR-PAY-007, PAR-PAY-008, PAR-PAY-009', ''),
    ('stage', 'Side effects'): ('', ACTIONS),
    ('retry mechanism', 'Checkout cascade'): ('PAR-PAY-005', ''),
    ('retry mechanism', 'Outside dunning service'): ('PAR-PAY-007', ''),
    ('retry mechanism', 'Child merchant'): ('PAR-PAY-008', ''),
    ('retry mechanism', 'Offer dunning profile'): ('PAR-PAY-009', ''),
    ('retry mechanism', 'Kill response codes'): ('PAR-PAY-011', ''),
    ('retry mechanism', 'Route auto-deactivation'): ('PAR-PAY-012', ''),
    ('retry mechanism', 'Fallback merchant at reactivation'): ('', ACTIONS),
    ('retry mechanism', 'Staff retry of a declined charge'): ('', ACTIONS),
}


def form_fields():
    rows = list(csv.DictReader(open(FIELDS)))
    found = []
    for label, (function, batch) in FORMS.items():
        names = sorted({row['field'] for row in rows if row['function'] == function
                        and row['commented_out'] == 'FALSE' and row['kind'] == 'form field'})
        found += [(label, name, SWEEP if name in AUDIT else batch) for name in names]
    return found


def named_fields(covers):
    """Return {(label, field)} for every "label `field`, `field`" segment of a Covers line."""
    named = set()
    labels = sorted(FORMS, key=len, reverse=True)
    for segment in re.split(r';', covers):
        segment = segment.strip()
        for label in labels:
            if re.match(re.escape(label) + r' ', segment):
                for field in re.findall(r'([a-z0-9_]+)', segment[len(label):].split('(')[0]):
                    named.add((label, field))
                break
    return named


def main():
    matrix = list(csv.DictReader(open(MATRIX)))
    known = {row['id'] for row in matrix}
    for by, _ in MAPPED.values():
        for row_id in filter(None, (part.strip() for part in by.split(','))):
            if row_id not in known:
                sys.exit(f'item mapped to a row that does not exist: {row_id}')

    naming = collections.defaultdict(list)
    for row in matrix:
        for key in named_fields(row['covers']):
            naming[key].append(row['id'])

    output = []
    for (kind, name), (by, planned) in MAPPED.items():
        output.append({'kind': kind, 'id': name, 'name': name, 'where': 'doc 02', 'covered_by': by,
                       'status': 'covered' if by else 'not yet', 'planned': planned})
    fields = form_fields()
    denominator = {(label, name) for label, name, _ in fields}
    for label, name, batch in fields:
        by = naming.get((label, name), [])
        output.append({'kind': 'field', 'id': f'{label}: {name}', 'name': name, 'where': f'{label} form',
                       'covered_by': ', '.join(by), 'status': 'covered' if by else 'not yet',
                       'planned': '' if by else batch})

    with open(OUT, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0].keys()))
        writer.writeheader()
        writer.writerows(output)

    summary = collections.Counter((row['kind'], row['status']) for row in output)
    for key in sorted(summary):
        print(key, summary[key])
    outside = sorted(f'{label}: {name}' for label, name in naming
                     if (label, name) not in denominator and (label, name) not in NAMED_HIDDEN)
    if outside:
        sys.exit(f'named in Covers but not a live form field (typo, or add to NAMED_HIDDEN): {outside}')


main()
