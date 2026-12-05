"""Generate docs/parity/offers-and-billing.csv from the parity matrix document.

Rows come from each "### PAR-OFF-NNN" section; the verdict and confidence come from the
batch index tables; defects come from the index in docs/defect-findings.md.
Run from the repository root after each batch, before tools/parity_coverage.py.
"""
import csv
import re

MATRIX = 'docs/parity/offers-and-billing.md'
DEFECTS = 'docs/defect-findings.md'
OUT = 'docs/parity/offers-and-billing.csv'


def clean(value):
    return re.sub(r'\*\*|\*|`', '', value).strip()


def main():
    text = open(MATRIX).read()
    defects_text = open(DEFECTS).read()

    defects = {}
    for match in re.finditer(r'^\| (DEF-\d+) \|.*\| ([^|]*) \|\s*$', defects_text, re.M):
        for number in re.findall(r'PAR-OFF-(\d+)', match.group(2)):
            defects.setdefault(int(number), []).append(match.group(1))
        for extra in re.findall(r'PAR-OFF-\d+((?:, \d{3})+)', match.group(2)):
            for number in re.findall(r'\d{3}', extra):
                defects.setdefault(int(number), []).append(match.group(1))

    index = {}
    batch_of = {}
    batch = 0
    for line in text.splitlines():
        heading = re.match(r'^## Batch (\d+)', line)
        if heading:
            batch = int(heading.group(1))
        row = re.match(r'^\| (PAR-OFF-\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|', line)
        if row:
            index[row.group(1)] = [clean(part) for part in row.groups()[1:]]
            batch_of[row.group(1)] = batch

    rows = []
    parts = re.split(r'^### (PAR-OFF-\d+) ', text, flags=re.M)
    for position in range(1, len(parts), 2):
        identifier, body = parts[position], parts[position + 1]
        title, verdict, confidence = index[identifier]

        def field(name):
            found = re.search(r'^- \*\*' + name + r':\*\* (.*)$', body, re.M)
            return clean(found.group(1)) if found else ''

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
