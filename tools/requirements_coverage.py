"""Check that every defect and every parity row is covered by a requirement.

Reads the defect table in docs/defect-findings.md, the scenario tables in docs/parity/*.md, and every
"Covers:" line in docs/requirements/*.md. A defect or row counts as covered when a Covers line names it,
either in full ("DEF-078", "PAR-OFF-031") or as a later number in a list that starts with its prefix
("DEF-045, 077", "PAR-OFF-029, 044"). Ranges ("PAR-OFF-001 to 012") are expanded.
Rows listed in MOVED are covered by another matrix on purpose.

Before reporting, the check runs on a copy of the requirements with one covered item removed (a mutant);
if the mutant is not caught, it refuses to report. Exit status 1 when anything is uncovered.
Run from the repository root: python3 tools/requirements_coverage.py
"""
import glob
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MOVED = {"PAR-OFF-087": "moved to integrations (PAR-INT rows)"}


def covers_text(files):
    return "".join(line for f in files for line in pathlib.Path(f).read_text().splitlines(keepends=True)
                   if "Covers:" in line[:20])


def named(text):
    found = set()
    for prefix_match in re.finditer(r"\b(DEF|PAR-[A-Z]+)-(\d{3})((?:(?:, | to )\d{3})*)", text):
        prefix, first, rest = prefix_match.group(1), int(prefix_match.group(2)), prefix_match.group(3)
        numbers, previous = [first], first
        for joiner, number in re.findall(r"(, | to )(\d{3})", rest):
            number = int(number)
            if joiner == " to ":
                numbers.extend(range(previous + 1, number + 1))
            else:
                numbers.append(number)
            previous = number
        found.update(f"{prefix}-{n:03d}" for n in numbers)
    return found


def targets():
    defects = set(re.findall(r"^\| (DEF-\d{3}) \|", (ROOT / "docs/defect-findings.md").read_text(), re.M))
    rows = set()
    for f in glob.glob(str(ROOT / "docs/parity/*.md")):
        rows.update(re.findall(r"^\| (PAR-[A-Z]+-\d{3}) \|", pathlib.Path(f).read_text(), re.M))
    return defects, rows - set(MOVED)


MARKER = re.compile(r"\bproposed [A-Z]\d+\b")


def proposed_markers(files):
    """Leftover '(proposed X)' markers: a decision that is settled must not still read as proposed."""
    found = []
    for f in files:
        for n, line in enumerate(pathlib.Path(f).read_text().splitlines(), 1):
            for m in MARKER.finditer(line):
                found.append(f"{pathlib.Path(f).name}:{n}: {m.group(0)}")
    return found


def uncovered(text, defects, rows):
    covered = named(text)
    return sorted(defects - covered), sorted(rows - covered)


def main():
    files = sorted(glob.glob(str(ROOT / "docs/requirements/*.md")))
    text = covers_text(files)
    defects, rows = targets()
    missing_defects, missing_rows = uncovered(text, defects, rows)

    covered_defects = sorted(defects - set(missing_defects))
    if covered_defects:
        victim = covered_defects[-1]
        mutant = re.sub(rf"\b{victim}\b", "DEF-XXX", text)
        mutant = re.sub(rf"(DEF-\d{{3}}(?:, \d{{3}})*), {victim[4:]}\b", r"\1", mutant)
        if victim not in uncovered(mutant, defects, rows)[0]:
            print(f"SELF-TEST FAILED: removing {victim} from the Covers lines was not caught; not reporting")
            return 2

    if MARKER.search("x (proposed D99) y") is None or MARKER.search("x (D99) y") is not None:
        print("SELF-TEST FAILED: the proposed-marker check does not tell a marker from a settled reference; not reporting")
        return 2
    markers = proposed_markers(files)

    print(f"{len(defects)} defects, {len(rows)} parity rows ({len(MOVED)} moved), {len(files)} requirement documents")
    print(f"uncovered defects: {missing_defects or 'none'}")
    print(f"uncovered parity rows: {missing_rows or 'none'}")
    print(f"leftover proposed markers: {markers or 'none'}")
    return 1 if missing_defects or missing_rows or markers else 0


if __name__ == "__main__":
    sys.exit(main())
