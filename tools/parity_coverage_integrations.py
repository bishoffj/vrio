"""Build the parity coverage list for integrations, judged by outcome.

Connection libraries: every file in the old system's libraries/connection folder must sit in exactly one
outcome group (GROUPS); pass the folder as the first argument when the old repository is not at
~/sublytics. Groups must name existing libraries and rows that exist in the matrix.

Form fields (docs/decisions.md, 2026-12-05): every live field of the 21 connection, push-data and
postback forms (179 counted per form). Each field must be named in a row's Covers line (written after its form's
function name) or listed in OUT with the reason it is out of scope, never both. A Covers name that
is not a live field of its form, an OUT entry that is not a live field, or a change in the
denominator stops the tool. Reads docs/parity/integrations.csv (run tools/parity_matrix_csv.py integrations
first). Writes docs/parity/integrations-coverage.csv. Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/integrations.csv'
OUT_FILE = 'docs/parity/integrations-coverage.csv'
FORMS = ['connection', 'connection_backfill', 'connection_cart', 'connection_cart_edit', 'connection_marketing_action', 'connection_marketing_action_customer', 'connection_marketing_automation', 'connection_marketing_list', 'connection_marketing_list_customer', 'connection_offer_map', 'connection_push_data', 'connection_push_data_item', 'connection_push_data_item_connection', 'connection_push_data_item_edit', 'connection_push_data_request', 'connection_push_data_request_item', 'connection_api_test', '_sf__connection_wiz_submit', 'order_postback', 'order_offer_postback', 'transaction_postback']
EXPECTED_FIELDS = 179

# (form, field) -> reason it is out of this domain.
OUT = {
    ('connection_api_test', 'connection_id'): 'screen tool that tests a connection: no billing outcome',
    ('connection_api_test', 'id'): 'screen tool that tests a connection: no billing outcome',
    ('connection_api_test', 'div'): 'screen tool that tests a connection: no billing outcome',
    ('_sf__connection_wiz_submit', 'Company'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'FirstName'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'LastName'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'Contact_Role__c'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'Billing_Platform__c'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'Store_Admin_URL__c'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'Store_Connection_Made__c'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
    ('_sf__connection_wiz_submit', 'Billing_Connection_Made__c'): "Vrio's own sales lead form sent to Salesforce: not merchant billing",
}

# Outcome group (parity row) -> connection libraries in it. Each library in exactly one group.
GROUPS = {
    'PAR-INT-001': ['Cartrover', 'Curexa', 'Deacom', 'Emi', 'Everlife', 'Fuldotcom', 'Fulfilio', 'Fulfillment_ninja', 'Fulfillmentlab', 'Gogomeds', 'Insureship', 'Lifefile', 'Lifefilev2', 'Logiwa', 'Logiwav2', 'Newliferx', 'Pharmacyhub', 'Pharmetika', 'Precision', 'Precisionv2', 'Readycloud', 'Rxroute', 'Seago', 'Shipedge', 'Shipfusion', 'Shiphero', 'Shipoffers', 'Shipstation', 'Shipstationv2', 'Stalco', 'Sumool', 'Telegra', 'Threepl', 'Veeqo', 'Vox', 'Wizlo'],
    'PAR-INT-002': ['Aria', 'Authorizenetcon', 'Chargebee', 'Clickbank', 'Cratejoy', 'Healthyhabits', 'Konnektive', 'Limelight', 'M1', 'Magento', 'Ordergroove', 'Recharge', 'Recurly', 'Shopify', 'Shopifybold', 'Shopifyrecharge', 'Sticky', 'Stickyv2', 'Stripecon', 'Stripeconnection', 'Sublyticsimport', 'Tungstenrev', 'Woo', 'Zuora'],
    'PAR-INT-003': ['Cb911', 'Cbdefense', 'Chargebackdotcom', 'Midigator', 'Optimalalerts', 'Transactclear'],
    'PAR-INT-004': ['Idandcredit', 'Kount', 'Kount360', 'Nofraud', 'Whitepages'],
    'PAR-INT-005': ['Avalara', 'Taxcloud', 'Taxify', 'Taxjar'],
    'PAR-INT-006': ['Loqate'],
    'PAR-INT-007': ['Cardinsight', 'Ltvx'],
    'PAR-INT-008': ['Flex', 'Flexfactorcon'],
    'PAR-INT-009': ['Paayconnection', 'Spreedlyconnection', 'Vriopaymentvault'],
    'PAR-INT-010': ['Activecampaign', 'Klaviyo', 'Liftlogic', 'Mbconsulting', 'Ontraport', 'Sendgridcon', 'Sendlane', 'Smtpserver', 'Twiliocon', 'Undigital', 'Vicidial'],
    'PAR-INT-011': ['Adwords', 'Converge', 'Fb', 'Gorgias', 'Othermarketing', 'Sublyticstracking'],
    'PAR-INT-012': ['Access', 'Affinity', 'Fitterapp', 'Inteq', 'Nutraboom', 'Ocenture', 'Rapid', 'Rapidreward', 'Slyce360'],
    'PAR-INT-013': ['Builderio', 'Vriocheckout'],
    'PAR-INT-014': ['Webhookcon', 'Webhookv2'],
    'PAR-INT-015': ['Googledrive', 'Sublyticsbilling'],
}
LIBRARIES = '~/sublytics/application/libraries/connection'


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


def check_groups(matrix_ids):
    import os
    folder = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else LIBRARIES)
    if not os.path.isdir(folder):
        sys.exit(f'connection library folder not found: {folder} (pass it as the first argument)')
    libraries = {os.path.splitext(name)[0] for name in os.listdir(folder) if name.endswith('.php')}
    placed = [library for members in GROUPS.values() for library in members]
    twice = sorted({library for library in placed if placed.count(library) > 1})
    if twice:
        sys.exit(f'connection library in more than one group: {twice}')
    missing = sorted(libraries - set(placed))
    if missing:
        sys.exit(f'connection library in no group: {missing}')
    stale = sorted(set(placed) - libraries)
    if stale:
        sys.exit(f'group names a library that does not exist: {stale}')
    unknown = sorted(row for row in GROUPS if row not in matrix_ids)
    if unknown:
        sys.exit(f'group mapped to a row that does not exist: {unknown}')
    print('connection libraries', len(libraries), 'in', len(GROUPS), 'groups')


def main():
    check_groups({row['id'] for row in csv.DictReader(open(MATRIX))})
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
