"""Build the parity coverage list for campaign settings that change billing.

Denominator (docs/decisions.md, 2026-12-05): every live field of the seven campaign settings forms
(198 counted per form). Each field must be named in a row's Covers line (written after its form's
function name) or listed in OUT with the reason it is out of scope, never both. A Covers name that
is not a live field of its form, an OUT entry that is not a live field, or a change in the
denominator stops the tool. Reads docs/parity/campaigns.csv (run tools/parity_matrix_csv.py campaigns
first). Writes docs/parity/campaigns-coverage.csv. Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/campaigns.csv'
OUT_FILE = 'docs/parity/campaigns-coverage.csv'
FORMS = ['campaign', 'campaign_simple', 'campaign_setup', 'campaign_checkout', 'campaign_offers',
         'campaign_offers_add', 'campaign_offer']
EXPECTED_FIELDS = 198

# (form, field) -> reason it is out of this domain.
OUT = {
    ('campaign', 'campaign_checkout_confirm_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_global_js'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_global_css'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_global_seo_title'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_global_seo_keywords'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_global_seo_description'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_primary_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_secondary_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_header_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_footer_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_primary_font_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_secondary_font_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_portal_nav_font_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_portal_footer_font_color'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_primary_font'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_secondary_font'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_primary_file'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_primary'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_secondary_file'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_secondary'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_icon_file'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_logo_icon'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_title'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_google_tag_manager'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_type_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_style'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_upsell_offer_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_terms_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_privacy_policy_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_contact_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_phone_required'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_mobile_cart_display'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_phone_validate'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_editable'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign', 'campaign_checkout_editable_override'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_setup', 'internal_offer_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_type'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'connection_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'connection_offer_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'connection_data_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'synced_connection'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'date_sync'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_gift'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_terms'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'incart_upsell'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'postcart_upsell'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_weight'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_price'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_length'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_skippable'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_multiple_shipments'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_multiple_count'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'offer_cycle_multiple_shipments_interval'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'return_profile_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'quantity_discount_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'connection_item_data_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_date_sync'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_sku'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_category'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_shippable'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'fulfillment_connection'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_option_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'items_option_variation_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_variation_data_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'item_variation_date_sync'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'items_option_variation_sku'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'variation_offer_id'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'variation_offer_name'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_setup', 'variation_offer_sync'): 'outside-platform catalogue sync view: integrations domain',
    ('campaign_checkout', 'campaign_hosted_checkout'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_storefront_distribution_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_type_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_style'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_upsell_offer_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_pixel_connection_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_facebook'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_google_analytics'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_google_tag_manager'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_marketing_connection_id'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_title'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_logo_img'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_logo_file'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_logo'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_footer'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_css'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_success_content'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_js'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
    ('campaign_checkout', 'campaign_checkout_terms_url'): 'storefront look, content, scripts, analytics or checkout behaviour: Webdra (doc 10)',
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
