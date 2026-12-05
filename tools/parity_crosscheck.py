"""Cross-check the parity review against the old system's inventories.

Four ledgers (decisions 2026-12-05, "Cross-checks"):
1. Forms: every live form in docs/inventory/generated/fields.csv is counted field by field in one domain's
   coverage tool, or traced at form level in rows (FORM_TRACE), or out of Billing with its owner (FORM_OUT).
2. Batch jobs: every job in batch-jobs.csv is traced in rows or out with a reason (JOBS).
3. API: every routable state-changing endpoint in api-endpoints.csv (method starting "do") validates a form
   placed by ledger 1, or is traced in rows (NO_FORM_ENDPOINTS). Reads the old controllers to find the forms.
4. Money actions: every action in money-actions.csv is traced in rows (MONEY).
A row ID that does not exist, an entry for something not in the inventory, a form placed twice, or anything
unplaced stops the tool. Writes docs/parity/cross-checks.csv. Run from the repository root:
    python3 tools/parity_crosscheck.py [path to sublytics/application/controllers]
"""
import ast
import collections
import csv
import glob
import os
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
JOBS_CSV = 'docs/inventory/generated/batch-jobs.csv'
API_CSV = 'docs/inventory/generated/api-endpoints.csv'
MONEY_CSV = 'docs/inventory/generated/money-actions.csv'
CONTROLLERS = '~/sublytics/application/controllers'
OUT_FILE = 'docs/parity/cross-checks.csv'

# Domain coverage tools and how each names its forms.
DOMAIN_TOOLS = {
    'campaigns': 'tools/parity_coverage_campaigns.py', 'notices and events': 'tools/parity_coverage_notices.py',
    'integrations': 'tools/parity_coverage_integrations.py', 'fulfilment': 'tools/parity_coverage_fulfilment.py',
    'customer': 'tools/parity_coverage_customer.py', 'reporting': 'tools/parity_coverage_reporting.py',
    'tenant settings': 'tools/parity_coverage_tenant.py',
}
OFFER_FORMS = ['offer', 'offer_edit', 'offer_cycle', 'order_offer']
# Forms a domain counts but lists every field of as out, handing the form to another domain.
HANDED_OVER = {('alert', 'notices and events'): 'reporting', ('alert_event', 'notices and events'): 'reporting'}

WEBDRA = 'storefront and checkout: Webdra (doc 10)'
VAULT = 'card and bank data entry: Vrio Vault (doc 10)'
WORKSPACE = 'tenancy, staff users, roles and onboarding: Workspace (doc 10)'
SCRIPTGATE = 'ads, traffic and attribution: ScriptGate'
PLATFORM = 'platform operations (logs, job activity); no merchant-facing behaviour'
HELPER = 'helper form with no stored field'

FORM_TRACE = {
    'route_log': ['PAR-PAY-001'], 'route_test': ['PAR-PAY-060'], 'route_merchant_add': ['PAR-PAY-013'],
    'route_merchant_data': ['PAR-PAY-013'], 'sale_reprocess': ['PAR-PAY-051'],
    'chargeback': ['PAR-PAY-056', 'PAR-ORD-049'], 'cancel_type': ['PAR-OFF-059', 'PAR-ORD-025', 'PAR-FUL-010'],
    'skip_type': ['PAR-OFF-065', 'PAR-FUL-009'], 'shipping_reship_type': ['PAR-FUL-013'],
    'currency': ['PAR-PAY-034', 'PAR-PAY-058'], 'payment_method': ['PAR-PAY-034'],
    'payment_method_fields': ['PAR-PAY-034', 'PAR-PAY-043'], 'cash_fields': ['PAR-PAY-053'],
    'check_fields': ['PAR-PAY-053'], 'bulk_update': ['PAR-ORD-058'], 'bulk_update_record': ['PAR-ORD-058'],
    'marketing_list': ['PAR-INT-010', 'PAR-REP-008'], 'update_customer_data': ['PAR-INT-010'],
    'fields': ['PAR-INT-016', 'PAR-PAY-033'], 'fields_wizard': ['PAR-INT-016'], 'add': ['PAR-CAT-014', 'PAR-OFF-068'],
    'register': ['PAR-CUS-010'], 'new_password': ['PAR-CUS-010'], 'reset_password': ['PAR-CUS-010'],
    'update_password': ['PAR-CUS-010'], '_2fa_code': ['PAR-CUS-010'],
}
FORM_OUT = {
    **{form: WEBDRA for form in [
        'campaign_collection', 'campaign_custom_domain', 'campaign_item', 'campaign_item_edit', 'campaign_items',
        'campaign_items_add', 'campaign_menu', 'campaign_menu_item', 'campaign_page', 'campaign_page_blank',
        'campaign_page_edit', 'campaign_page_property', 'campaign_page_section', 'campaign_page_section_property',
        'campaign_redirect', 'campaign_review', 'campaign_tracking_pixel', 'checkout_link', 'checkout_upgrade',
        'storefrontUpgrade', 'add_vrio_fields', 'theme_colors', 'theme_logos', 'footer', 'format_property_field',
        'format_sections', 'address', 'shipping_address', 'payment_address', 'payment_billing_address',
        'one_page_payment_address', 'one_page_payment_billing_address', 'customer_info', 'hidden', 'csrf',
        'address_states', 'add_address_fields', 'states']},
    **{form: VAULT for form in ['payment', 'bank_fields', 'digital_wallet_fields', 'payment_verify',
                                'generate_payment_form', 'addCard']},
    **{form: WORKSPACE for form in ['group', 'team', 'team_user', 'user', 'user_edit', 'user_permission', 'user_reset',
                                    'prospect', 'vrio_prospect', 'vrio_testdrive', 'shopify_prospect', 'shopify_shop']},
    **{form: SCRIPTGATE for form in ['ad', 'tracker', 'visit']},
    **{form: PLATFORM for form in ['apilog', 'cron_activity']},
    **{form: HELPER for form in ['settings', 'tracking', 'get_ids']},
    'duplicate': 'screen action that copies a campaign, discount or item; the copy\'s settings are traced in their domains',
}

OUT_JOB = 'out: '
JOBS = {
    ('Batch', 'check_access'): OUT_JOB + 'access check for the job routes',
    ('Batch', 'trigger'): OUT_JOB + 'starts jobs through an internal endpoint (platform scheduling)',
    ('Batch', 'process'): ['PAR-PAY-003', 'PAR-PAY-047', 'PAR-PAY-055'],
    ('Batch', 'pause'): ['PAR-OFF-050', 'PAR-ORD-026'],
    ('Batch', 'expire'): ['PAR-OFF-054', 'PAR-ORD-027'],
    ('Batch', 'consent'): ['PAR-ORD-052', 'PAR-PAY-047'],
    ('Batch', 'capture'): ['PAR-PAY-050'],
    ('Batch', 'auto_capture'): ['PAR-PAY-050', 'PAR-CMP-005'],
    ('Batch', 'responder_event'): ['PAR-NOT-002', 'PAR-NOT-003'],
    ('Batch', 'responder'): ['PAR-NOT-003'],
    ('Batch', 'partial_responder'): ['PAR-NOT-005'],
    ('Batch', 'order_abandoned'): ['PAR-NOT-005', 'PAR-NOT-006'],
    ('Batch', 'ship'): ['PAR-FUL-004'], ('Batch', 'track'): ['PAR-FUL-005'], ('Batch', 'delivery'): ['PAR-FUL-006'],
    ('Batch', 'chargebacks'): ['PAR-ORD-049', 'PAR-PAY-056', 'PAR-INT-003'],
    ('Batch', 'fraud'): OUT_JOB + 'does nothing: its one call is commented out',
    ('Batch', 'clean_api_log'): OUT_JOB + PLATFORM, ('Batch', 'move_api_log'): OUT_JOB + PLATFORM,
    ('Batch', 'delete_inactive_customer_cards'): OUT_JOB + 'card retention: Vrio Vault; deletes nothing today (DEF-075)',
    ('Batch', 'check_inactive_users'): OUT_JOB + WORKSPACE,
    ('Batch', 'marketing'): ['PAR-REP-008'], ('Batch', 'alert'): ['PAR-REP-004'], ('Batch', 'schedule'): ['PAR-REP-011'],
    ('Batch', 'init_cache_reports'): ['PAR-REP-005'], ('Batch', 'counter'): ['PAR-REP-005'],
    ('Batch', 'widget'): ['PAR-REP-005'],
    ('Batch', 'init_backfill'): ['PAR-INT-002'], ('Batch', 'init_connection_push'): ['PAR-INT-017'],
    ('Batch', 'init_connection'): ['PAR-INT-002'], ('Batch', 'init_event_push'): ['PAR-NOT-006', 'PAR-INT-014'],
    ('Batch', 'init_event_push_type'): ['PAR-NOT-006', 'PAR-INT-014'], ('Batch', 'init_forecast'): ['PAR-REP-001'],
    ('Batch', 'init_backfill_calculate'): ['PAR-REP-001'], ('Batch', 'validate_connection'): ['PAR-INT-002'],
    ('Batch', 'init_sublytics_tracking'): ['PAR-INT-011'],
    ('Batch', 'init_warm_lambda'): OUT_JOB + 'keeps serverless functions warm (platform)',
    ('Batch', 'customer_calculation'): ['PAR-CUS-001'], ('Batch', 'cache_merchants'): ['PAR-PAY-035'],
    ('Batch', 'check_export'): ['PAR-REP-006'], ('Batch', 'check_bulk_update'): ['PAR-ORD-058'],
    ('Batch', 'init_etl'): ['PAR-REP-001'], ('Batch', 'init_etl_new'): ['PAR-REP-001'],
    ('Batch', 'refresh_tokens'): ['PAR-REP-001'],
    ('Batch_php8', 'check_access'): OUT_JOB + 'access check for the job routes',
    ('Batch_php8', 'facebook'): ['PAR-INT-011'], ('Batch_php8', 'init_ad_spend'): ['PAR-INT-011', 'PAR-REP-001'],
    ('Fpbatch', 'init_connection_v2'): ['PAR-INT-002'], ('Fpbatch', 'direct_fetch'): ['PAR-INT-002'],
    ('Webhookbatch', 'init_connection_webhooks'): ['PAR-INT-014'], ('Webhookbatch', 'direct_fetch'): ['PAR-INT-002'],
    ('Appprocess', 'clean_log'): OUT_JOB + PLATFORM,
    ('Appprocess', 'job_check'): OUT_JOB + 'batch server health; job locks are PAR-TEN-008',
    ('Appprocess', 'backfill_check'): ['PAR-INT-002'],
    ('Appprocess', 'refreshRedis'): OUT_JOB + 'cache refresh (platform)',
    ('Appprocess', 'checkPendingAcmCerts'): OUT_JOB + 'certificates for custom domains (Webdra)',
    ('Trigger', 'index'): OUT_JOB + 'empty entry point',
    ('Trigger', 'check_connection_missing_all'): ['PAR-INT-002'], ('Trigger', 'validate_connection_all'): ['PAR-INT-002'],
    ('Trigger', 'update_keys'): OUT_JOB + 'loads platform keys from parameter storage (platform)',
    ('Trigger', 'validate_connection_qbops'): ['PAR-INT-002', 'PAR-TEN-001'],
    ('Trigger', 'cache_counts'): OUT_JOB + 'cache refresh (platform)',
    ('Trigger', 'sns'): OUT_JOB + 'notification entry point (platform)',
}

# Routable state-changing endpoints that validate no form, and the rows that trace them.
NO_FORM_ENDPOINTS = {
    'cart/doadd': ['out: storefront cart: Webdra; what it places is traced in PAR-ORD-001 to 016'],
    'cart/dodelete': ['out: storefront cart: Webdra'], 'cart/doedit': ['out: storefront cart: Webdra'],
    'customer/doadd': ['PAR-CUS-001'], 'customer/dodelete': ['PAR-CUS-005'],
    'item/doaddoffer': ['PAR-CAT-011'], 'item/dodelete': ['PAR-CAT-030'], 'item_category/dodelete': ['PAR-CAT-030'],
    'offer/dodeleteswap': ['PAR-OFF-052'], 'reward_profile/doclaimreward': ['PAR-CAT-021'],
    'shipment/dodeleteitem': ['PAR-FUL-012'], 'shipment/dofetchtracking': ['PAR-FUL-005'],
    'shipment/dorepost': ['PAR-FUL-011'], 'shopify_shop/doeditdomain': ['PAR-INT-013'],
    'transaction/dochangeprice': ['PAR-OFF-045'], 'transaction/dochangescheduled': ['PAR-OFF-024'],
    'transaction/doreorder': ['out: builds a storefront cart from an earlier charge for a reorder link: Webdra'], 'user/dodelete': ['out: ' + WORKSPACE],
}

MONEY = {
    ('Bulk_update', 'doReprocess'): ['PAR-ORD-058', 'PAR-PAY-051'], ('Customer', 'doAddCredit'): ['PAR-ORD-057'],
    ('Order', 'doProcess'): ['PAR-PAY-001'], ('Order', 'doProcess3ds'): ['PAR-PAY-026'],
    ('Order', 'doCapture'): ['PAR-PAY-050'], ('Order', 'doCompleteReward'): ['PAR-ORD-057'],
    ('Sale', 'doReprocess'): ['PAR-PAY-051'], ('Shipment', 'doProcess'): ['PAR-FUL-008'],
    ('Transaction', 'doProcess'): ['PAR-ORD-047'], ('Transaction', 'doCapture'): ['PAR-PAY-050'],
    ('Transaction', 'doProcessCheck'): ['PAR-PAY-053'], ('Transaction', 'doProcessCash'): ['PAR-PAY-053'],
    ('Transaction', 'doReprocess'): ['PAR-PAY-051'], ('Transaction', 'doRefund'): ['PAR-PAY-048'],
    ('Transaction', 'doChargeback'): ['PAR-ORD-049'], ('Transaction', 'doReverse'): ['PAR-ORD-048'],
    ('Transaction', 'doAlert'): ['PAR-ORD-049', 'PAR-TEN-004'], ('Transaction', 'doVoid'): ['PAR-PAY-049'],
    ('Transaction', 'doChangePrice'): ['PAR-OFF-045'], ('Transaction', 'doApplyBalance'): ['PAR-ORD-057'],
}


def consts(path):
    out = {}
    for node in ast.parse(open(path).read()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return out


def live_forms():
    names = collections.defaultdict(set)
    for row in csv.DictReader(open(FIELDS)):
        if row['kind'] == 'form field' and row['commented_out'] == 'FALSE':
            names[row['function']].add(row['field'])
    return names


def domain_forms(live):
    placed = collections.defaultdict(list)
    for form in OFFER_FORMS:
        placed[form].append('offers and billing')
    source = open('tools/parity_coverage_payments.py').read()
    for form in re.findall(r"\('([a-z_0-9]+)', [A-Z]+\)", source):
        placed[form].append('payments and routing')
    excluded = consts('tools/parity_coverage_orders.py')['EXCLUDED']
    for form in live:
        if form not in excluded and (form.startswith(('order', 'transaction', 'gift_card', 'orders_gift_card',
                                                      'customer_balance')) or form == 'cart'):
            placed[form].append('orders and subscriptions')
    for forms in consts('tools/parity_coverage_catalogue.py')['BATCHES'].values():
        for form in forms:
            placed[form].append('catalogue')
    for domain, path in DOMAIN_TOOLS.items():
        for form in consts(path)['FORMS']:
            placed[form].append(domain)
    for (form, domain), receiver in HANDED_OVER.items():
        if domain in placed.get(form, []) and receiver in placed[form]:
            placed[form].remove(domain)
    return placed


def all_rows():
    rows = set()
    for path in glob.glob('docs/parity/*.md'):
        rows.update(re.findall(r'^### (PAR-[A-Z]+-\d{3}) ', open(path).read(), re.M))
    return rows


def endpoint_forms(controllers, controller, method):
    files = {name.lower(): name for name in os.listdir(controllers)}
    name = files.get(controller.lower() + '.php')
    if not name:
        return None
    source = open(os.path.join(controllers, name), errors='ignore').read()
    match = re.search(r'function\s+' + re.escape(method) + r'\s*\(', source, re.I)
    if not match:
        return None
    body = source[match.end():]
    following = re.search(r'\n\s*(public|private|protected)?\s*function\s+\w+\s*\(', body)
    body = body[:following.start()] if following else body
    forms = set(re.findall(r"fields->(?:validate|get_post|get_form|get_multiple)\(\s*['\"]([A-Za-z_0-9]+)['\"]", body))
    for assignment in re.findall(r'\$(?:field_method|validate|form)\s*=\s*[^;]*;', body):
        forms.update(re.findall(r"['\"]([A-Za-z_0-9]+)['\"]", assignment))
    return forms


def main():
    controllers = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else CONTROLLERS)
    live = live_forms()
    rows = all_rows()
    errors = []
    output = []

    def check_rows(kind, key, refs):
        if isinstance(refs, str):
            return
        missing = [ref for ref in refs if not ref.startswith('out: ') and ref not in rows]
        if missing:
            errors.append(f'{kind} {key}: rows that do not exist {missing}')

    placed = domain_forms(live)
    for form in sorted(live):
        places = [f'counted in {d}' for d in placed.get(form, [])]
        if form in FORM_TRACE:
            places.append('traced in ' + ', '.join(FORM_TRACE[form]))
            check_rows('form', form, FORM_TRACE[form])
        if form in FORM_OUT:
            places.append('out: ' + FORM_OUT[form])
        if len(places) != 1:
            errors.append(f'form {form}: placed {len(places)} times {places}')
        output.append({'ledger': 'form', 'item': form, 'placed': '; '.join(places)})
    for form in sorted(set(FORM_TRACE) | set(FORM_OUT)):
        if form not in live:
            errors.append(f'form {form}: listed but not a live form')

    jobs = {(r['controller'], r['method']) for r in csv.DictReader(open(JOBS_CSV))}
    for job in sorted(jobs):
        refs = JOBS.get(job)
        if refs is None:
            errors.append(f'job {job[0]}::{job[1]}: not placed')
            continue
        check_rows('job', job, refs)
        output.append({'ledger': 'batch job', 'item': f'{job[0]}::{job[1]}',
                       'placed': refs if isinstance(refs, str) else 'traced in ' + ', '.join(refs)})
    for job in sorted(set(JOBS) - jobs):
        errors.append(f'job {job[0]}::{job[1]}: listed but not in the inventory')

    not_routable = 0
    seen = set()
    for row in csv.DictReader(open(API_CSV)):
        endpoint = (row['routed_to'] or row['endpoint']).lower()
        parts = endpoint.split('/')
        if len(parts) < 2 or not parts[1].startswith('do') or endpoint in seen:
            continue
        seen.add(endpoint)
        if row['routable_in_code'] != 'TRUE':
            not_routable += 1
            output.append({'ledger': 'api', 'item': endpoint, 'placed': 'not routable in code (allowlist only)'})
            continue
        forms = endpoint_forms(controllers, parts[0], parts[1])
        if forms is None:
            errors.append(f'api {endpoint}: controller or method not found under {controllers}')
            continue
        placed_forms = [f for f in forms if f in live]
        if placed_forms:
            output.append({'ledger': 'api', 'item': endpoint, 'placed': 'forms ' + ', '.join(sorted(placed_forms))})
        elif endpoint in NO_FORM_ENDPOINTS:
            check_rows('api', endpoint, NO_FORM_ENDPOINTS[endpoint])
            refs = NO_FORM_ENDPOINTS[endpoint]
            label = '; '.join(refs) if all(r.startswith('out: ') for r in refs) else 'traced in ' + ', '.join(refs)
            output.append({'ledger': 'api', 'item': endpoint, 'placed': label})
        else:
            errors.append(f'api {endpoint}: validates no placed form ({sorted(forms)}) and is not traced')
    for endpoint in sorted(set(NO_FORM_ENDPOINTS) - seen):
        errors.append(f'api {endpoint}: listed but not a state-changing endpoint in the inventory')

    actions = {(r['controller'], r['method']) for r in csv.DictReader(open(MONEY_CSV))}
    for action in sorted(actions):
        if action not in MONEY:
            errors.append(f'money action {action[0]}::{action[1]}: not traced')
            continue
        check_rows('money action', action, MONEY[action])
        output.append({'ledger': 'money action', 'item': f'{action[0]}::{action[1]}',
                       'placed': 'traced in ' + ', '.join(MONEY[action])})
    for action in sorted(set(MONEY) - actions):
        errors.append(f'money action {action[0]}::{action[1]}: listed but not in the inventory')

    if errors:
        sys.exit('\n'.join(errors))
    with open(OUT_FILE, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['ledger', 'item', 'placed'])
        writer.writeheader()
        writer.writerows(output)
    summary = collections.Counter()
    for row in output:
        summary[(row['ledger'], row['placed'].split(' ')[0])] += 1
    for key in sorted(summary):
        print(key, summary[key])
    print('api endpoints not routable in code:', not_routable)


main()
