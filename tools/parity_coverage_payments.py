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
ELIGIBILITY = 'batch 6: eligibility and BIN profiles'
ACTIONS = 'batch 7: staff payment actions and side effects'
DUNNING = 'batch 2 follow-up'
SWEEP = 'batch 8 sweep'

# Form label used in Covers lines -> (fields.csv function, planned batch).
# Rulesets are not here: they are report segments (reporting domain; decisions 2026-12-05).
FORMS = {
    'merchant': ('merchant', MERCHANT),
    'route': ('route', ROUTING),
    'route merchant': ('route_merchant', ROUTING),
    'dunning step': ('dunning_cycle', DUNNING),
    'dunning profile': ('dunning', DUNNING),
    'merchant group': ('merchant_group', ROUTING),
    'BIN profile entry': ('bin_profile_bin', ELIGIBILITY),
    'BIN profile': ('bin_profile', ELIGIBILITY),
    'gateway response code': ('gateway_code', EXECUTE),
    'gateway': ('gateway', EXECUTE),
    'order 3DS record': ('order_3ds', EXECUTE),
}
AUDIT = {'created_by', 'modified_by', 'date_created', 'date_modified'}
# Gateway library settings (gateway_variable_N slots), classified by label (decisions 2026-12-05).
# Business behaviour is counted and must be named in a row's Covers as: gateway settings "Label", "Label".
GATEWAY_BUSINESS = {
    'Allow Non-3DS Fallback',
    'Attempt 3D Secure',
    'Customer Vault Enabled',
    'Decline Status Requires Action',
    'Force 3DS for EEA cards',
    'Pass 3DS Exempt Flag',
    'Pass Additional Descriptor Data',
    'Pass Additional Merchant Data',
    'Pass AllowDuplicateSignup',
    'Pass AllowNoCVV',
    'Pass Merchant Descriptor',
    'Pass MOTO Channel',
    'Pass MOTO Payment Type',
    'Pass Stored Credentials (CIT/MIT) Data and Billing Method',
    'Request 3DS Exemptions',
    'Responder From',
    'Responder From Email',
    'Run Verificatiosn',
    'Setup billing agreement',
    'Store cards in the ECRYPT vault',
    'Use installment as billing method',
    'Use vault',
}
# Connector configuration: credentials, keys, account, site, terminal and product IDs, endpoints,
# sandbox and API version switches. Out: the payment provider's (Vrio Vault).
GATEWAY_CONFIGURATION = {
    "$merchant ? 'Integration Name' : 'ConvesioPay Account Password'",
    "$merchant ? 'Secret Key' : 'ConvesioPay Account Email'",
    'Access Token',
    'Account number',
    'API Account id',
    'API Account Password',
    'API Entity ID',
    'API key',
    'Api key',
    'Api Key',
    'API Key',
    'API Key Password',
    'API Key Username',
    'API Login',
    'API Login (x_login)',
    'API Password',
    'API Pin',
    'Api Publishable key',
    'Api Secret',
    'Api secret key',
    'API Secret Key',
    'API secret key',
    'API Shared Secret Key',
    'Api Static Token',
    'Api token',
    'API Token',
    'API token',
    'API Transaction Key',
    'API User ID',
    'API Username',
    'Backend Merchant Application ID',
    'Backend Merchant Secret',
    'Backend Non-Recurring Sub Account Number',
    'Backend Recurring Sub Account Number',
    'Bearer Token',
    'Client ID',
    'Client Key',
    'Client secret',
    'Client Secret',
    'Company Prefix (Live Only)',
    'Connect Account ID',
    'DataLink Password',
    'DataLink Username',
    'Device Guid',
    'Disable Automatic Payments',
    'Disable Redirects for Automatic Payments',
    'Domain',
    'Domain association file',
    'Dynamic Product ID',
    'Frontend Merchant Application ID',
    'Frontend Merchant Application Secret',
    'Frontend Sub Account Number',
    'gateway_variable_1',
    'gateway_variable_2',
    'gateway_variable_3',
    'gateway_variable_4',
    'Google Merchant id',
    'ICS ID',
    'Instance ID',
    'Live Environment',
    'Merchant',
    'Merchant Account',
    'Merchant Account ID',
    'Merchant account id',
    'Merchant Account Number',
    'Merchant Account Sequence',
    'Merchant Id',
    'Merchant ID',
    'Merchant id',
    'Merchant Password',
    'Mid',
    'Moneris store id',
    'One-time Sale Product Code',
    'One-time Sale Product Code (Auth)',
    'Partner',
    'Password',
    'PayPal Merchant email address',
    'PayPal Merchant id',
    'Post Back Tracking',
    'Private API Key',
    'Private key',
    'Private Key',
    'Private Key (PEM)',
    'Processing Channel ID',
    'Processor ID',
    'Public API key',
    'Public API Key',
    'Public key',
    'Public Key',
    'Rebills Sale Product Code',
    'Rebills Sale Product Code (Auth)',
    'Sandbox',
    'Sandbox Mode',
    'Security Key',
    'Send VRIO Transaction ID',
    'Shared Secret',
    'Site ID',
    'Spreedly Token',
    'Status',
    'Store ID',
    'Stripe account id',
    'Terminal ID',
    'Terminal Key',
    'Terminal Number',
    'Test Mode',
    'Transaction Key (x_tran_key)',
    'Use Preferred Payments endpoint',
    'Use sandbox',
    'Use Sandbox Environment',
    'Use US processor (default CA)',
    'User',
    'User ID',
    'Username',
    'Using Previous API Version',
    'Vendor',
    'Vendor ID',
    'Webhook Subscriber Key',
}

# Fields named in Covers on purpose although no live form shows them (commented out).
NAMED_HIDDEN = {('route merchant', 'child_merchant_id')}

# Pipeline, stages and mechanisms: (kind, name) -> (rows that cover it, planned batch when not covered).
MAPPED = {
    ('override path', 'Capture of an earlier authorisation'): ('PAR-PAY-001', ''),
    ('override path', 'Merchant posted in the request'): ('PAR-PAY-001', ''),
    ('override path', 'Campaign fixed merchant'): ('PAR-PAY-001', ''),
    ('override path', 'Route posted in the request'): ('PAR-PAY-001', ''),
    ('override path', 'Campaign route'): ('PAR-PAY-001', ''),
    ('route step', '1 Max attempts per order on the route'): ('PAR-PAY-014', ''),
    ('route step', '2 Customer merchant groups'): ('PAR-PAY-015', ''),
    ('route step', '3 Reattempt restriction'): ('PAR-PAY-016', ''),
    ('route step', '4 Route BIN block per merchant'): ('PAR-PAY-017', ''),
    ('route step', '5 Item routing'): ('PAR-PAY-018', ''),
    ('route step', '6 Caps'): ('PAR-PAY-019', ''),
    ('route step', '7 Merchant group fallback'): ('PAR-PAY-015', ''),
    ('route step', '8 3DS rules'): ('PAR-PAY-020', ''),
    ('route step', '9 BIN priority'): ('PAR-PAY-017', ''),
    ('route step', '10 Priority'): ('PAR-PAY-021', ''),
    ('route step', '11 Connection priority (outside routing service)'): ('PAR-PAY-022', ''),
    ('route step', '12 Pick by route type'): ('PAR-PAY-023', ''),
    ('stage', 'Eligibility'): ('PAR-PAY-041, PAR-PAY-042, PAR-PAY-043, PAR-PAY-044, PAR-PAY-045, PAR-PAY-046, PAR-PAY-047', ''),
    ('stage', 'Route'): ('PAR-PAY-001, PAR-PAY-003, PAR-PAY-013', ''),
    ('stage', 'Execute'): ('PAR-PAY-025, PAR-PAY-026, PAR-PAY-027, PAR-PAY-028, PAR-PAY-029, PAR-PAY-030', ''),
    ('stage', 'Classify'): ('PAR-PAY-024, PAR-PAY-025', ''),
    ('stage', 'Decide'): ('PAR-PAY-005, PAR-PAY-006, PAR-PAY-007, PAR-PAY-008, PAR-PAY-009', ''),
    ('stage', 'Side effects'): ('PAR-PAY-048, PAR-PAY-049, PAR-PAY-050, PAR-PAY-052, PAR-PAY-053, PAR-PAY-055, PAR-PAY-056', ''),
    ('retry mechanism', 'Checkout cascade'): ('PAR-PAY-005', ''),
    ('retry mechanism', 'Outside dunning service'): ('PAR-PAY-007', ''),
    ('retry mechanism', 'Child merchant'): ('PAR-PAY-008', ''),
    ('retry mechanism', 'Offer dunning profile'): ('PAR-PAY-009', ''),
    ('retry mechanism', 'Kill response codes'): ('PAR-PAY-011', ''),
    ('retry mechanism', 'Route auto-deactivation'): ('PAR-PAY-012', ''),
    ('retry mechanism', 'Fallback merchant at reactivation'): ('PAR-PAY-037', ''),
    ('retry mechanism', 'Staff retry of a declined charge'): ('PAR-PAY-051', ''),
}


def form_fields():
    rows = list(csv.DictReader(open(FIELDS)))
    found = []
    for label, (function, batch) in FORMS.items():
        names = sorted({row['field'] for row in rows if row['function'] == function
                        and row['commented_out'] == 'FALSE' and row['kind'] == 'form field'})
        found += [(label, name, SWEEP if name in AUDIT else batch) for name in names]
    return found


def gateway_labels():
    rows = list(csv.DictReader(open(FIELDS)))
    labels = {re.sub(r'\s+', ' ', row['name'].strip()) for row in rows
              if row['source_file'].startswith('application/libraries/gateway/')
              and row['field'].startswith('gateway_variable') and row['commented_out'] == 'FALSE'
              and row['kind'] == 'form field'}
    unclassified = sorted(labels - GATEWAY_BUSINESS - GATEWAY_CONFIGURATION)
    if unclassified:
        sys.exit(f'gateway setting labels not classified: {unclassified}')
    stale = sorted((GATEWAY_BUSINESS | GATEWAY_CONFIGURATION) - labels)
    if stale:
        sys.exit(f'classified gateway labels no longer live: {stale}')
    return labels


def named_fields(covers):
    """Return {(label, field)} for every "label `field`, `field`" segment of a Covers line,
    and ('gateway setting', label) for every 'gateway settings "Label", "Label"' segment."""
    named = set()
    labels = sorted(FORMS, key=len, reverse=True)
    for segment in re.split(r';', covers):
        segment = segment.strip()
        if re.match(r'gateway settings? ', segment):
            for label in re.findall(r'"([^"]+)"', segment):
                named.add(('gateway setting', label))
            continue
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
    gateway_labels()
    for label in sorted(GATEWAY_BUSINESS, key=str.lower):
        by = naming.get(('gateway setting', label), [])
        output.append({'kind': 'gateway setting', 'id': label, 'name': label, 'where': 'gateway libraries',
                       'covered_by': ', '.join(by), 'status': 'covered' if by else 'not yet',
                       'planned': '' if by else EXECUTE})
    fields = form_fields()
    denominator = {(label, name) for label, name, _ in fields}
    denominator |= {('gateway setting', label) for label in GATEWAY_BUSINESS}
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
