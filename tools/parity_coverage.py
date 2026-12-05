"""Build the parity coverage list for offers and billing.

Denominator: doc 14 capabilities (section 1), interaction rows (sections 2.5 to 2.7)
and the offer and offer cycle form fields from docs/inventory/generated/fields.csv.
Coverage: which parity rows (docs/parity/offers-and-billing.csv) name each item.
Writes docs/parity/offers-and-billing-coverage.csv. Run from the repository root.
"""
import collections
import csv
import fnmatch
import re
import sys

PLAN = 'docs/plan/14-offer-model-proposal-v1.md'
FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/offers-and-billing.csv'
PAYMENTS_MATRIX = 'docs/parity/payments-and-routing.md'
OUT = 'docs/parity/offers-and-billing-coverage.csv'

BATCH_3 = 'batch 3 follow-up'
BATCH_4 = 'batch 4 follow-up'
BATCH_5 = 'batch 5 follow-up'
BATCH_6 = 'batch 6 follow-up'
BATCH_7 = 'batch 7 sweep'
FOLLOW_UP = 'batch 1 follow-up'

CAPABILITY_BATCH = {
    **{n: FOLLOW_UP for n in [1, 2, 3, 4, 5, 6, 7, 8, 9]},
    **{n: 'batch 2 follow-up' for n in [10, 11, 12, 13, 14, 15, 20]},
    **{n: BATCH_3 for n in [27, 28, 29, 30]},
    **{n: BATCH_4 for n in [18, 19, 21, 22, 23, 25, 26]},
    **{n: BATCH_5 for n in [16, 17, 32, 35]},
    **{n: BATCH_6 for n in [24, 31, 33, 34, 36, 37]},
    **{n: BATCH_7 for n in [38, 39, 40]},
    41: BATCH_4,
}

# Interaction rows: (section, name) -> (parity rows that cover it, planned batch when not covered).
INTERACTION = {
    ('2.5', 'Final vs repeat'): ('PAR-OFF-003', ''),
    ('2.5', 'Final vs loop'): ('PAR-OFF-006', ''),
    ('2.5', 'Final on a middle step'): ('PAR-OFF-005', ''),
    ('2.5', 'Final and a decline'): ('PAR-OFF-009', ''),
    ('2.5', 'Final and $0'): ('PAR-OFF-081', ''),
    ('2.5', 'Final set by staff vs reactivation'): ('PAR-OFF-010, PAR-OFF-011', ''),
    ('2.5', 'Final and "authorise first renewal"'): ('PAR-OFF-016', ''),
    ('2.5', 'Loop'): ('PAR-OFF-007, PAR-OFF-008', ''),
    ('2.5', 'Frequency change vs steps'): ('PAR-OFF-025', ''),
    ('2.5', 'Signup price vs renewals'): ('PAR-OFF-029, PAR-OFF-030', ''),
    ('2.5', 'Variation prices'): ('PAR-OFF-031', ''),
    ('2.5', 'Swap offer'): ('PAR-OFF-052', ''),
    ('2.5', 'Swap to an offer without that step number'): ('PAR-OFF-052', ''),
    ('2.5', 'Skip'): ('PAR-OFF-048', ''),
    ('2.5', 'Skip a shipment on a prepaid step'): ('PAR-OFF-065', ''),
    ('2.5', 'Dunning discount'): ('PAR-OFF-039', ''),
    ('2.5', 'Expiry'): ('PAR-OFF-054', ''),
    ('2.5', 'Completion status'): ('PAR-OFF-080', ''),
    ('2.6', 'Shipping on renewals'): ('PAR-OFF-041', ''),
    ('2.6', 'Shipping profile thresholds'): ('PAR-OFF-042', ''),
    ('2.6', 'Routing at checkout'): ('PAR-PAY-001', ''),
    ('2.6', 'Routing set on the offer'): ('PAR-PAY-002', ''),
    ('2.6', 'Routing on renewals'): ('PAR-PAY-003, PAR-PAY-004', ''),
    ('2.6', 'Next date after a recovered decline'): ('PAR-OFF-022', ''),
    ('2.6', 'Recovered decline on a day-of-month plan'): ('PAR-OFF-023', ''),
    ('2.6', 'Staff "schedule from today"'): ('PAR-OFF-024', ''),
    ('2.6', 'Charge hour options'): ('PAR-OFF-021', ''),
    ('2.6', 'Plan completed (final)'): ('PAR-OFF-073', ''),
    ('2.6', 'Signup price override and upsells'): ('PAR-OFF-079', ''),
    ('2.7', 'Tax timing'): ('PAR-OFF-044', ''),
    ('2.7', 'Customer balance timing'): ('PAR-OFF-044', ''),
    ('2.7', 'Pause'): ('PAR-OFF-050', ''),
    ('2.7', 'Unpause'): ('PAR-OFF-051', ''),
    ('2.7', 'Expiry'): ('PAR-OFF-054', ''),
    ('2.7', '"Days before charge" notices'): ('PAR-OFF-070', ''),
    ('2.7', 'Gift subscriptions'): ('PAR-OFF-077', ''),
    ('2.7', 'Gift card balance across lines'): ('PAR-OFF-046', ''),
    ('2.7', 'Upsell priced from its parent'): ('PAR-OFF-079', ''),
    ('2.7', 'Cart-level flat discount across offers'): ('PAR-OFF-037', ''),
}

# Fields planned for a batch other than their capability's.
FIELD_BATCH = {'offer_cycle_shipping_price': BATCH_3}

# Fields that no capability row in doc 14 section 1 names, placed by hand.
FIELD_CAPABILITY_EXTRA = {
    'offer_id': 'identity', 'offer_cycle_id': 'identity', 'original_offer_id': 'C40',
    'created_by': 'audit', 'modified_by': 'audit', 'date_created': 'audit', 'date_modified': 'audit',
    'offer_name': 'C38', 'offer_notes': 'C38', 'offer_active': 'C40', 'offer_cycle_active': 'C2',
    'campaign_id': 'C26', 'offer_configuration': 'quick setup', 'offer_price': 'quick setup',
    'offer_cycles': 'quick setup', 'initial_item_id': 'quick setup', 'quick_search': 'screen only',
    '(computed)': 'screen only', 'preview_offer_result': 'screen only', 'offer_image_file': 'C38',
    'offer_image_img': 'C38', 'primary_offer_category_id': 'C38', 'secondary_offer_category_id': 'C38',
    'offer_cycle_weight': 'C2', 'timeframe_frequency': 'C10', 'shipping_timeframe_frequency': 'C16',
    'offer_cycle_shipping_price': 'C2', 'responder_id': 'C36', 'charge_responder_id': 'C36',
    'charge_responder_id_bypass': 'C36', 'fulfillment_responder_id': 'C36', 'delivered_responder_id': 'C36',
    'shipped_responder_id': 'C36', 'responder_trigger_type_id': 'C36', 'responder_trigger_days': 'C36',
    'responder_once_per_cycle': 'C36', 'offer_upsell': 'C33', 'offers_upsells': 'C33',
    'offers_post_upsells': 'C33', 'offers_recurring_upsells': 'C33',
    'fulfillment_delay_timeframe_disable': 'C17', 'shipping_cutoff_timeframe_next': 'C15',
}

# Subscription record (order_offer form) fields: capability, or a group for display and identity.
SUBSCRIPTION_FIELD_CAPABILITY = {
    'status_type_id': 'C19', 'date_pause': 'C19', 'date_unpause': 'C19',
    'date_expiration': 'C22', 'date_reactivate': 'C22',
    'cancel_by': 'C41', 'cancel_type': 'C41', 'cancel_type_id': 'C41', 'date_cancel': 'C41',
    'order_offer_price': 'C28', 'order_offer_shipping': 'C28', 'order_offer_quantity': 'C21', 'item_id': 'C21',
    'discount_id': 'C29', 'charge_timeframe_id': 'C20', 'charge_timeframe_name': 'C20', 'is_recurring': 'C1',
    'fulfillment_delay_timeframe_id': 'C17', 'offer_cycle_multiple_shipments_count': 'C16',
    'current_shipment_id': 'C16', 'current_shipment_prepaid_cycle': 'C16', 'shipped_shipments_count': 'C16',
    'total_shipments_count': 'C16', 'is_gift': 'C24', 'gift_date': 'C24', 'gift_email': 'C24', 'gift_name': 'C24',
    'gift_status': 'C24', 'order_offer_upsell': 'C33', 'parent_order_offer_id': 'C33',
    'connection_order_offer_id': 'C39', 'connection_status_type_name': 'C39', 'linked_status_type_id': 'C39',
    'offer_id': 'C21', 'date_ordered': 'C25',
}
SUBSCRIPTION_DISPLAY = 'display or identity'


def capabilities(plan):
    section = plan[plan.index('## 1.'):plan.index('## 2.')]
    found = []
    for line in section.splitlines():
        match = re.match(r'\| C(\d+) \| ([^|]+) \| (.+) \|$', line)
        if match:
            found.append((int(match.group(1)), match.group(2).strip(), match.group(3)))
    return found


def form_fields():
    rows = list(csv.DictReader(open(FIELDS)))
    found = []
    for form, functions in [('offer', ['offer', 'offer_edit']), ('offer cycle', ['offer_cycle']),
                            ('subscription', ['order_offer'])]:
        names = sorted({row['field'] for row in rows if row['function'] in functions
                        and row['commented_out'] == 'FALSE' and row['kind'] == 'form field'})
        found += [(form, name) for name in names]
    return found


def field_capability(field, capability_rows):
    if field in FIELD_CAPABILITY_EXTRA:
        return FIELD_CAPABILITY_EXTRA[field]
    for number, _, where in capability_rows:
        tokens = re.findall(r'`([^`]+)`', where)
        for token in tokens:
            if not token.startswith('_') and fnmatch.fnmatch(field, token):
                return f'C{number}'
        bases = [token for token in tokens if re.fullmatch(r'[a-z][a-z_]*', token)]
        suffixes = [token for token in tokens if token.startswith('_')]
        for base in bases:
            for suffix in suffixes:
                if field == base + suffix:
                    return f'C{number}'
    return 'unplaced'


def main():
    plan = open(PLAN).read()
    matrix = list(csv.DictReader(open(MATRIX)))
    capability_rows = capabilities(plan)
    if len(capability_rows) != 41:
        sys.exit(f'expected 41 capabilities, found {len(capability_rows)}')

    known_rows = {row['id'] for row in matrix}
    known_rows |= set(re.findall(r'^### (PAR-PAY-\d+)', open(PAYMENTS_MATRIX).read(), re.M))
    for by, _ in INTERACTION.values():
        for row_id in filter(None, (part.strip() for part in by.split(','))):
            if row_id not in known_rows:
                sys.exit(f'interaction mapped to a row that does not exist: {row_id}')

    covering = collections.defaultdict(list)
    for row in matrix:
        for first, last in re.findall(r'C(\d+)(?: to C(\d+))?', row['covers']):
            for number in range(int(first), int(last or first) + 1):
                covering[number].append(row['id'])

    def rows_naming(field):
        pattern = re.compile(r'(?<![a-z_])' + re.escape(field) + r'(?![a-z_])')
        return [row['id'] for row in matrix
                if pattern.search(re.sub(r'[;:][^;:]*\(subscription record\)', '', row['covers']))
                or pattern.search(row['old_result'])]

    def rows_naming_subscription(field):
        pattern = re.compile(r'(?<![a-z_])' + re.escape(field) + r'(?![a-z_])')
        return [row['id'] for row in matrix
                if 'subscription record' in row['covers'] and pattern.search(row['covers'])]

    field_rows = []
    for form, name in form_fields():
        if form == 'subscription':
            capability = SUBSCRIPTION_FIELD_CAPABILITY.get(name, SUBSCRIPTION_DISPLAY)
        else:
            capability = field_capability(name, capability_rows)
        by = rows_naming_subscription(name) if form == 'subscription' else rows_naming(name)
        if capability.startswith('C'):
            batch = CAPABILITY_BATCH[int(capability[1:])]
        else:
            batch = BATCH_7
        batch = FIELD_BATCH.get(name, batch)
        field_rows.append({'kind': 'field', 'id': f'{form}: {name}', 'name': name, 'where': f'{form} form',
                           'capability': capability, 'covered_by': ', '.join(by),
                           'status': 'covered' if by else 'not yet', 'planned': '' if by else batch})

    output = []
    for number, name, _ in capability_rows:
        mine = [row for row in field_rows if row['capability'] == f'C{number}']
        done = [row for row in mine if row['status'] == 'covered']
        if not covering[number]:
            status = 'not yet'
        elif mine and len(done) < len(mine):
            status = f'partly ({len(done)} of {len(mine)} fields)'
        else:
            status = 'covered'
        output.append({'kind': 'capability', 'id': f'C{number}', 'name': name, 'where': 'doc 14 §1',
                       'capability': f'C{number}', 'covered_by': ', '.join(covering[number]),
                       'status': status, 'planned': '' if status == 'covered' else CAPABILITY_BATCH[number]})

    for section in ['2.5', '2.6', '2.7']:
        start = plan.index(f'### {section}')
        end = plan.index('### ', start + 5)
        for line in plan[start:end].splitlines():
            if line.startswith('| ') and not line.startswith(('| Interaction |', '| Link |')):
                name = line.split('|')[1].strip()
                if (section, name) not in INTERACTION:
                    sys.exit(f'interaction row not mapped: {section} {name}')
                by, planned = INTERACTION[(section, name)]
                output.append({'kind': 'interaction', 'id': f'§{section} {name}', 'name': name,
                               'where': f'doc 14 §{section}', 'capability': '', 'covered_by': by,
                               'status': 'covered' if by else 'not yet', 'planned': planned})
    output += field_rows

    with open(OUT, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(output[0].keys()))
        writer.writeheader()
        writer.writerows(output)

    summary = collections.Counter((row['kind'], row['status'].split(' (')[0]) for row in output)
    for key in sorted(summary):
        print(key, summary[key])
    print('unplaced fields:', [row['name'] for row in field_rows if row['capability'] == 'unplaced'])


main()
