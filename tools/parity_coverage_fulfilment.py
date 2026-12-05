"""Build the parity coverage list for fulfilment release.

Denominator (docs/decisions.md, 2026-12-05): every live field of the 22 fulfilment forms
(176 counted per form). Each field must be named in a row's Covers line (written after its form's
function name) or listed in OUT with the reason it is out of scope, never both. A Covers name that
is not a live field of its form, an OUT entry that is not a live field, or a change in the
denominator stops the tool. Reads docs/parity/fulfilment.csv (run tools/parity_matrix_csv.py
fulfilment first). Writes docs/parity/fulfilment-coverage.csv. Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/fulfilment.csv'
OUT_FILE = 'docs/parity/fulfilment-coverage.csv'
FORMS = ['fulfillment_router', 'fulfillment_router_record', 'return_profile', 'shipment', 'shipment_address',
         'shipment_cancel', 'shipment_deliver', 'shipment_edit', 'shipment_error', 'shipment_item', 'shipment_item_delete',
         'shipment_item_edit', 'shipment_post', 'shipment_process', 'shipment_reship', 'shipment_return', 'shipment_rma',
         'shipment_scheduled', 'shipment_skip', 'shipment_swap_item', 'shipment_tracking', 'shipment_unskip']
EXPECTED_FIELDS = 176

# (form, field) -> reason it is out of this domain.
OUT = {
    ('shipment_return', 'warning'): 'screen-only text block on the return screen; not stored',
    ('shipment_return', 'return-confirmation'): 'screen-only text block on the return screen; not stored',
    ('shipment_rma', 'return-confirmation'): 'screen-only text block on the RMA screen; not stored',
}


def normal(name):
    return re.sub(r'[\[\]()]', '', name)


def form_fields():
    names = collections.defaultdict(set)
    for row in csv.DictReader(open(FIELDS)):
        if row['kind'] == 'form field' and row['commented_out'] == 'FALSE' and row['function'] in FORMS:
            names[row['function']].add(normal(row['field']))
    total = sum(len(fields) for fields in names.values())
    if total != EXPECTED_FIELDS:
        sys.exit(f'denominator changed: {total} fields (expected {EXPECTED_FIELDS}); update the decision and this tool')
    return names


def named_fields(covers, forms):
    named = set()
    for segment in covers.split(';'):
        words = re.findall(r'[A-Za-z0-9_]+', segment.split('(')[0])
        if words and words[0] in forms:
            named.update((words[0], word) for word in words[1:])
    return named


def main():
    names = form_fields()
    stale = sorted(f'{form}: {field}' for form, field in OUT if field not in names.get(form, set()))
    if stale:
        sys.exit(f'listed out but not a live field: {stale}')
    naming = collections.defaultdict(list)
    for row in csv.DictReader(open(MATRIX)):
        for key in named_fields(row['covers'], names):
            naming[key].append(row['id'])
    stray = sorted(f'{form}: {field}' for form, field in naming if field not in names[form])
    if stray:
        sys.exit(f'named in Covers but not a live field of that form (typo?): {stray}')
    both = sorted(f'{form}: {field}' for form, field in naming if (form, field) in OUT)
    if both:
        sys.exit(f'both covered and listed out: {both}')
    output = []
    for form in FORMS:
        for field in sorted(names[form]):
            by = naming.get((form, field), [])
            status = 'covered' if by else ('out' if (form, field) in OUT else 'not yet')
            output.append({'kind': 'field', 'id': f'{form}: {field}', 'form': form, 'covered_by': ', '.join(by),
                           'status': status, 'reason': OUT.get((form, field), '')})
    with open(OUT_FILE, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0].keys()))
        writer.writeheader()
        writer.writerows(output)
    summary = collections.Counter(row['status'] for row in output)
    for key in sorted(summary):
        print(key, summary[key])
    if summary.get('not yet'):
        sys.exit('fields neither covered nor listed out')


main()
