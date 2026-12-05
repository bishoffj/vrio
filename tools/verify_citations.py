"""Verify the code citations in the review documents against the old system.

Checks every `Class::method` and every `File.php` NNN cited in docs/defect-findings.md,
docs/security-findings.md and docs/parity/*.md:
- `Class::method`: a file Class.php exists under the application folder and defines function method.
- `File.php` NNN (also "NNN to MMM", "NNN onward"): File.php exists and has at least NNN lines.
A citation that fails is printed with where it was cited, and the tool exits non-zero.
Writes docs/parity/citation-check.csv. Run from the repository root:
    python3 tools/verify_citations.py [path to sublytics/application]
"""
import collections
import csv
import glob
import os
import re
import sys

APPLICATION = '~/sublytics/application'
DOCS = ['docs/defect-findings.md', 'docs/security-findings.md'] + sorted(glob.glob('docs/parity/*.md'))
OUT_FILE = 'docs/parity/citation-check.csv'
# Names cited as Class::method that are not PHP classes in the repository (none expected).
NOT_PHP = set()


def index_files(application):
    files = collections.defaultdict(list)
    for path in glob.glob(os.path.join(application, '**', '*.php'), recursive=True):
        files[os.path.basename(path).lower()].append(path)
    return files


def main():
    application = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else APPLICATION)
    files = index_files(application)
    if not files:
        sys.exit(f'no PHP files under {application}')
    cache = {}

    def source(path):
        if path not in cache:
            cache[path] = open(path, errors='ignore').read()
        return cache[path]

    results = []
    for doc in DOCS:
        text = open(doc).read()
        for match in re.finditer(r'`([A-Za-z_][A-Za-z_0-9]*)::([A-Za-z_][A-Za-z_0-9]*)`', text):
            cls, method = match.groups()
            if cls in NOT_PHP:
                continue
            paths = files.get(cls.lower() + '.php', [])
            ok = any(re.search(r'function\s+' + re.escape(method) + r'\s*\(', source(p), re.I) for p in paths)
            line = text.count('\n', 0, match.start()) + 1
            results.append({'doc': doc, 'doc_line': line, 'citation': f'{cls}::{method}',
                            'result': 'ok' if ok else ('no such file' if not paths else 'no such function')})
        for match in re.finditer(r'`([A-Za-z_0-9/]+\.php)` (\d+)', text):
            name, number = match.group(1), int(match.group(2))
            paths = files.get(os.path.basename(name).lower(), [])
            ok = any(source(p).count('\n') + 1 >= number for p in paths)
            line = text.count('\n', 0, match.start()) + 1
            results.append({'doc': doc, 'doc_line': line, 'citation': f'{name} {number}',
                            'result': 'ok' if ok else ('no such file' if not paths else 'line beyond end of file')})
    with open(OUT_FILE, 'w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=['doc', 'doc_line', 'citation', 'result'])
        writer.writeheader()
        writer.writerows(results)
    bad = [r for r in results if r['result'] != 'ok']
    print(len(results), 'citations checked;', len(bad), 'failed')
    for r in bad:
        print(f"  {r['doc']}:{r['doc_line']} {r['citation']}: {r['result']}")
    if bad:
        sys.exit(1)


main()
