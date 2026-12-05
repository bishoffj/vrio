"""Build the parity coverage list for notices and events.

Denominator (docs/decisions.md, 2026-12-05): every live field of the 12 engagement forms
(139 counted per form). Each field must be named in a row's Covers line (written after its form's
function name) or listed in OUT with the reason it is out of scope, never both. A Covers name that
is not a live field of its form, an OUT entry that is not a live field, or a change in the
denominator stops the tool. Reads docs/parity/notices-and-events.csv (run tools/parity_matrix_csv.py
notices-and-events first). Writes docs/parity/notices-and-events-coverage.csv. Run from the repository root.
"""
import collections
import csv
import re
import sys

FIELDS = 'docs/inventory/generated/fields.csv'
MATRIX = 'docs/parity/notices-and-events.csv'
OUT_FILE = 'docs/parity/notices-and-events-coverage.csv'
FORMS = ['responder', 'responder_event', 'responder_resend', 'responder_send', 'partial_responder',
         'partial_responder_cycle', 'push_event', 'push_event_log', 'alert', 'alert_event', 'task', 'tasks_assignment']
EXPECTED_FIELDS = 139

# (form, field) -> reason it is out of this domain.
OUT = {
    ('alert', 'alert_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_name'): 'report threshold alerts: reporting domain',
    ('alert', 'report_id'): 'report threshold alerts: reporting domain',
    ('alert', 'company_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_additional_data'): 'report threshold alerts: reporting domain',
    ('alert', 'column_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_operator'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_threshold'): 'report threshold alerts: reporting domain',
    ('alert', 'timeframe_id'): 'report threshold alerts: reporting domain',
    ('alert', 'timeframe'): 'report threshold alerts: reporting domain',
    ('alert', 'filter_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alerts_users'): 'report threshold alerts: reporting domain',
    ('alert', 'ruleset_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alerts_methods'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_hour'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_minumum'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_minimum_column_id'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_stock'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_active'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_description'): 'report threshold alerts: reporting domain',
    ('alert', 'alert_notes'): 'report threshold alerts: reporting domain',
    ('alert', 'created_by'): 'report threshold alerts: reporting domain',
    ('alert', 'modified_by'): 'report threshold alerts: reporting domain',
    ('alert', 'date_created'): 'report threshold alerts: reporting domain',
    ('alert', 'date_modified'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_event_id'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_name'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_event_row_name'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_event_message'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_event_users'): 'report threshold alerts: reporting domain',
    ('alert_event', 'date_complete'): 'report threshold alerts: reporting domain',
    ('alert_event', 'alert_event_notes'): 'report threshold alerts: reporting domain',
    ('alert_event', 'date_created'): 'report threshold alerts: reporting domain',
    ('alert_event', 'date_modified'): 'report threshold alerts: reporting domain',
    ('task', 'task_id'): 'staff onboarding tasks: Workspace',
    ('task', 'task_identifier'): 'staff onboarding tasks: Workspace',
    ('task', 'task_name'): 'staff onboarding tasks: Workspace',
    ('task', 'task_description'): 'staff onboarding tasks: Workspace',
    ('task', 'task_template'): 'staff onboarding tasks: Workspace',
    ('task', 'task_priority'): 'staff onboarding tasks: Workspace',
    ('task', 'task_pinned'): 'staff onboarding tasks: Workspace',
    ('task', 'task_level'): 'staff onboarding tasks: Workspace',
    ('task', 'created_by'): 'staff onboarding tasks: Workspace',
    ('task', 'modified_by'): 'staff onboarding tasks: Workspace',
    ('task', 'date_created'): 'staff onboarding tasks: Workspace',
    ('task', 'date_modified'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_id'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'user_id'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'task_id'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_status'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_data'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_dismissed'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_due_date'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'tasks_assignment_expire_date'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'created_by'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'date_created'): 'staff onboarding tasks: Workspace',
    ('tasks_assignment', 'date_modified'): 'staff onboarding tasks: Workspace',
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
