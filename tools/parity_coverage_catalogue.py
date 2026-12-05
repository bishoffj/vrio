"""Build the parity coverage list for the catalogue beyond the offer.

Denominator (docs/decisions.md, 2026-12-05): the live form fields of the 50 catalogue forms listed
in BATCHES (604 fields counted per form): items, products and options; discounts, codes,
quantity discounts and promotions; upsell, reward, tax and shipping profiles; offer setup screens
and date rules not counted in offers and billing. Plus the discount application and quantity
discount type values (TYPES).
Coverage: a field is covered when a row's Covers line names it after its form, written as the
form's function name ("item item_name, item_sku"); a type value is covered when mapped to rows
below. A name that is not a live field of that form, a mapped row that does not exist, or a change
in the denominator stops the tool. Reads docs/parity/catalogue.csv (run tools/parity_matrix_csv.py
catalogue first). Writes docs/parity/catalogue-coverage.csv. Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/catalogue.csv'
OUT = 'docs/parity/catalogue-coverage.csv'

BATCHES = {
    'batch 1': ['item', 'item_add_wizard', 'item_edit', 'item_category', 'item_category_edit',
                'item_cost_history', 'item_link', 'item_option', 'item_option_value', 'items_option_variation',
                'items_option_variation_image', 'item_swap', 'item_offer', 'item_offers_add', 'item_campaign',
                'item_campaign_offer', 'product', 'product_edit', 'product_item', 'image', 'image_edit', 'tag',
                'replace_tags'],
    'batch 2': ['discount', 'discount_category', 'discount_category_edit', 'discount_cycle', 'quantity_discount',
                'quantity_discount_cycle', 'promotional_profile'],
    'batch 3': ['upsell', 'upsell_profile', 'upsell_profile_cycle', 'reward_profile', 'reward_profile_action',
                'reward_profile_claim', 'reward_profile_cycle', 'reward_profile_referral', 'tax_profile',
                'tax_profile_record', 'shipping_profile', 'shipping_profile_config'],
    'batch 4': ['offer_add_wizard', 'offer_category', 'offer_item', 'offer_item_wizard', 'offer_swap', 'offer_upsell',
                'timeframe', 'timeframe_frequency'],
}
FORM_BATCH = {form: batch for batch, forms in BATCHES.items() for form in forms}
EXPECTED_FORMS = 50
EXPECTED_FIELDS = 604

# Type values (discount_application_type, quantity_discount_cycle_type) -> (rows, planned batch).
TYPES = {
    'Discount applied at offer level': ('PAR-CAT-014', ''),
    'Discount applied at cart level': ('PAR-CAT-014', ''),
    'Quantity discount: percentage': ('PAR-CAT-017', ''),
    'Quantity discount: flat rate': ('PAR-CAT-017', ''),
}


def normal(name):
    """Field names as written in Covers lines: brackets and parentheses dropped ("offers[]" is "offers")."""
    return re.sub(r'[\[\]()]', '', name)


def form_fields():
    rows = list(csv.DictReader(open(FIELDS)))
    names = collections.defaultdict(set)
    for row in rows:
        if row['kind'] == 'form field' and row['commented_out'] == 'FALSE' and row['function'] in FORM_BATCH:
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
    for by, _ in TYPES.values():
        for row_id in filter(None, (part.strip() for part in by.split(','))):
            if row_id not in known:
                sys.exit(f'type mapped to a row that does not exist: {row_id}')

    naming = collections.defaultdict(list)
    for row in matrix:
        for key in named_fields(row['covers'], names):
            naming[key].append(row['id'])
    stray = sorted(f'{form}: {field}' for form, field in naming if field not in names[form])
    if stray:
        sys.exit(f'named in Covers but not a live field of that form (typo?): {stray}')

    output = []
    for value, (by, planned) in TYPES.items():
        output.append({'kind': 'type', 'id': value, 'form': 'type values', 'covered_by': by,
                       'status': 'covered' if by else 'not yet', 'planned': '' if by else planned})
    for form in sorted(names):
        for field in sorted(names[form]):
            by = naming.get((form, field), [])
            output.append({'kind': 'field', 'id': f'{form}: {field}', 'form': form,
                           'covered_by': ', '.join(by), 'status': 'covered' if by else 'not yet',
                           'planned': '' if by else FORM_BATCH[form]})

    with open(OUT, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0].keys()))
        writer.writeheader()
        writer.writerows(output)
    summary = collections.Counter((row['kind'], row['status']) for row in output)
    for key in sorted(summary):
        print(key, summary[key])


main()
