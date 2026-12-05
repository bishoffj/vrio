"""Generate a parity matrix CSV from its matrix document.

Domains: offers-and-billing (rows PAR-OFF-NNN, the default), payments-and-routing
(rows PAR-PAY-NNN), orders-and-subscriptions (rows PAR-ORD-NNN) catalogue (rows PAR-CAT-NNN) campaigns (rows PAR-CMP-NNN) notices-and-events (rows PAR-NOT-NNN) and integrations (rows PAR-INT-NNN). Pass the domain as the only argument.
Rows come from each "### PAR-XXX-NNN" section; the verdict and confidence come from the
batch index tables; defects come from the index in docs/defect-findings.md.
Run from the repository root after each batch, before the domain's coverage tool.
"""
import csv
import re
import sys

DOMAINS = {'offers-and-billing': 'OFF', 'payments-and-routing': 'PAY', 'orders-and-subscriptions': 'ORD', 'catalogue': 'CAT', 'campaigns': 'CMP', 'notices-and-events': 'NOT', 'integrations': 'INT', 'fulfilment': 'FUL', 'customer': 'CUS', 'reporting': 'REP', 'tenant-settings': 'TEN'}
DOMAIN = sys.argv[1] if len(sys.argv) > 1 else 'offers-and-billing'
if DOMAIN not in DOMAINS:
    sys.exit(f'unknown domain {DOMAIN}; expected one of {sorted(DOMAINS)}')
PREFIX = f'PAR-{DOMAINS[DOMAIN]}-'
MATRIX = f'docs/parity/{DOMAIN}.md'
DEFECTS = 'docs/defect-findings.md'
OUT = f'docs/parity/{DOMAIN}.csv'


def clean(value):
    return re.sub(r'\*\*|\*|`', '', value).strip()


def main():
    text = open(MATRIX).read()
    defects_text = open(DEFECTS).read()

    defects = {}
    for match in re.finditer(r'^\| (DEF-\d+) \|.*\| ([^|]*) \|\s*$', defects_text, re.M):
        for number in re.findall(re.escape(PREFIX) + r'(\d+)', match.group(2)):
            defects.setdefault(int(number), []).append(match.group(1))
        for extra in re.findall(re.escape(PREFIX) + r'\d+((?:, \d{3})+)', match.group(2)):
            for number in re.findall(r'\d{3}', extra):
                defects.setdefault(int(number), []).append(match.group(1))

    index = {}
    batch_of = {}
    batch = 0
    for line in text.splitlines():
        heading = re.match(r'^## Batch (\d+)', line)
        if heading:
            batch = int(heading.group(1))
        row = re.match(r'^\| (' + re.escape(PREFIX) + r'\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|', line)
        if row:
            index[row.group(1)] = [clean(part) for part in row.groups()[1:]]
            batch_of[row.group(1)] = batch

    rows = []
    parts = re.split(r'^### (' + re.escape(PREFIX) + r'\d+) ', text, flags=re.M)
    for position in range(1, len(parts), 2):
        identifier, body = parts[position], parts[position + 1]
        title, verdict, confidence = index[identifier]

        def field(name):
            found = re.search(r'^- \*\*' + name + r':\*\* (.*(?:\n  .*)*)', body, re.M)
            return clean(' '.join(line.strip() for line in found.group(1).splitlines())) if found else ''

        number = int(identifier.split('-')[2])
        rows.append({
            'id': identifier, 'batch': batch_of[identifier], 'scenario': title, 'verdict': verdict,
            'confidence': confidence, 'old_result': field('Old'), 'new_result': field('New'),
            'verdict_detail': field('Verdict'), 'covers': field('Covers'),
            'defects': ', '.join(sorted(set(defects.get(number, [])))),
        })

    with open(OUT, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'rows')


main()
