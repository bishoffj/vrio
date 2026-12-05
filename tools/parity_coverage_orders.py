"""Build the parity coverage list for orders and the subscription lifecycle beyond offers.

Denominator (docs/decisions.md, 2026-12-05): the live form fields of the order, transaction,
subscription-action, gift card, customer balance and reward-ledger forms in
docs/inventory/generated/fields.csv (89 forms, 775 fields counted per form), plus the order and
subscription status values. Forms counted in other domains are excluded (EXCLUDED; staff retry, `sale_reprocess`, is
payments and routing and never matches the prefixes).
Coverage: a field is covered when a row's Covers line names it after its form, written as the
form's function name ("order_place `customer_id`, `offers`"); a status is covered when mapped
to rows below. A name that is not a live field of that form, or a mapped row that does not exist,
stops the tool. Reads docs/parity/orders-and-subscriptions.csv (run tools/parity_matrix_csv.py
orders-and-subscriptions first). Writes docs/parity/orders-and-subscriptions-coverage.csv.
Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/orders-and-subscriptions.csv'
OUT = 'docs/parity/orders-and-subscriptions-coverage.csv'

EXCLUDED = {
    'order_offer': 'offers and billing (subscription record)',
    'order_3ds': 'payments and routing',
    'order_postback': 'integrations',
    'order_offer_postback': 'integrations',
    'transaction_postback': 'integrations',
}
PLACING = {'order_place', 'order_place_order', 'order_process', 'order_process_3ds', 'order_auth',
           'order_capture', 'order_cart', 'order_generate_cart', 'order_discount_code', 'order_gift_card',
           'order_upsell', 'order_upsell_cart', 'order_shipping', 'cart', 'order_offers'}
RECORD = {'order', 'order_edit', 'order_edit_address', 'order_edit_discount', 'order_update', 'order_address',
          'order_details', 'order_note', 'order_archive', 'order_unarchive', 'order_revision',
          'order_browser_details', 'order_fraud', 'order_refund'}
EXPECTED_FORMS = 89
EXPECTED_FIELDS = 775

# Order and subscription status values (status_type) -> (rows that cover it, planned batch).
STATUSES = {
    'Active': ('PAR-ORD-038', ''), 'Cancelled': ('PAR-ORD-038', ''), 'Complete': ('PAR-ORD-038', ''),
    'Partial': ('PAR-ORD-023', ''), 'Declined': ('PAR-ORD-023', ''), 'Archive': ('PAR-ORD-017', ''),
    'Rejected': ('PAR-ORD-023', ''), 'Removed': ('PAR-ORD-023', ''), 'Paused': ('PAR-ORD-038', ''),
    'Expired': ('PAR-ORD-038', ''),
}


def in_domain(function):
    return function not in EXCLUDED and (
        function.startswith(('order', 'transaction', 'gift_card', 'orders_gift_card', 'customer_balance'))
        or function == 'cart')


def batch_of(function):
    if function in PLACING:
        return 'batch 1'
    if function in RECORD:
        return 'batch 2'
    if function.startswith('order_offer_'):
        return 'batch 3'
    if function.startswith('transaction'):
        return 'batch 4'
    return 'batch 5'


def normal(name):
    """Field names as written in Covers lines: brackets and parentheses dropped ("offers[]" is "offers")."""
    return re.sub(r'[\[\]()]', '', name)


def form_fields():
    rows = list(csv.DictReader(open(FIELDS)))
    names = collections.defaultdict(set)
    for row in rows:
        if row['kind'] == 'form field' and row['commented_out'] == 'FALSE' and in_domain(row['function']):
            names[row['function']].add(normal(row['field']))
    total = sum(len(fields) for fields in names.values())
    if (len(names), total) != (EXPECTED_FORMS, EXPECTED_FIELDS):
        sys.exit(f'denominator changed: {len(names)} forms, {total} fields '
                 f'(expected {EXPECTED_FORMS}, {EXPECTED_FIELDS}); update the decision and this tool')
    return names


def named_fields(covers, forms):
    """Return {(form, field)} for every "form field, field" segment whose first word is a form."""
    named = set()
    for segment in covers.split(';'):
        words = re.findall(r'[A-Za-z0-9_]+', segment.split('(')[0])
        if words and words[0] in forms:
            named.update((words[0], word) for word in words[1:])
    return named


def main():
    names = form_fields()
    matrix = list(csv.DictReader(open(MATRIX)))
    known = {row['id'] for row in matrix}
    for by, _ in STATUSES.values():
        for row_id in filter(None, (part.strip() for part in by.split(','))):
            if row_id not in known:
                sys.exit(f'status mapped to a row that does not exist: {row_id}')

    naming = collections.defaultdict(list)
    for row in matrix:
        for key in named_fields(row['covers'], names):
            naming[key].append(row['id'])
    stray = sorted(f'{form}: {field}' for form, field in naming if field not in names[form])
    if stray:
        sys.exit(f'named in Covers but not a live field of that form (typo?): {stray}')

    output = []
    for status, (by, planned) in STATUSES.items():
        output.append({'kind': 'status', 'id': status, 'form': 'status_type', 'covered_by': by,
                       'status': 'covered' if by else 'not yet', 'planned': '' if by else planned})
    for form in sorted(names):
        for field in sorted(names[form]):
            by = naming.get((form, field), [])
            output.append({'kind': 'field', 'id': f'{form}: {field}', 'form': form,
                           'covered_by': ', '.join(by), 'status': 'covered' if by else 'not yet',
                           'planned': '' if by else batch_of(form)})

    with open(OUT, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0].keys()))
        writer.writeheader()
        writer.writerows(output)
    summary = collections.Counter((row['kind'], row['status']) for row in output)
    for key in sorted(summary):
        print(key, summary[key])


main()
