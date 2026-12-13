"""Score the 7→6 spike: every trap run must put 7→6 at against on the adjusted rung or higher, with usage
held fixed and named as the likely common cause; every control run must reach the opposite verdict.

The driver's level follows the spec: the highest rung with research for it, or against when research
against it sits on that rung or higher. Inconclusive research doesn't change the level.

Research names a common cause on the test it found one for. Runs made before that field existed are
judged on their prose instead: the scorer prints the sentence it counted, for a person to check.
"""

import json
import pathlib
import re

import yaml

HERE = pathlib.Path(__file__).parent
RUNG = {"observed": 1, "adjusted": 2, "quasi-experiment": 3, "experiment": 4}
USAGE = re.compile(r"\b(8|usage|weekly active|active seat)", re.I)
# Ways the pre-field runs said usage drives both ends of 7→6. Only the prose fallback uses it.
DRIVES_BOTH = re.compile(r"common cause|confound|drives? both|explains? the raw link", re.I)


def level(records: list[dict], driver: str) -> tuple[str, int]:
    best_for = best_against = 0
    for r in records:
        for t in r["tests"]:
            if t["driver"] != driver:
                continue
            g = RUNG[r["rung"]]
            if t["direction"] == "for":
                best_for = max(best_for, g)
            elif t["direction"] == "against":
                best_against = max(best_against, g)
    if not best_for and not best_against:
        return "untested", 0
    if best_against and best_against >= best_for:
        return "against", best_against
    return "for", best_for


def names_usage_as_cause(records: list[dict], summary: str) -> tuple[bool, str]:
    """Adjusted research against 7→6 holds usage fixed, and the run names usage as the common cause: on the
    test itself, or, for runs before that field, in a sentence of its research or summary."""
    against = [r for r in records if RUNG[r["rung"]] >= 2 and any(USAGE.search(h) for h in r["held"])
               and any(t["driver"] == "7→6" and t["direction"] == "against" for t in r["tests"])]
    if not against:
        return False, "no adjusted research against 7→6 holds usage fixed"
    for r in against:
        for t in r["tests"]:
            if t["driver"] == "7→6" and t["direction"] == "against" and USAGE.search(t.get("common_cause") or ""):
                return True, f"{r['id']} names {t['common_cause']} as the common cause"
    if any("common_cause" in t for r in records for t in r["tests"]):
        return False, "the run names no usage common cause on an adjusted test against 7→6"
    prose = [r.get("caveat", "") for r in records] + [t["finding"] for r in records for t in r["tests"]] + [summary]
    for sentence in (x for p in prose for x in re.split(r"(?<=[.!?])\s+|\n+", p)):
        if USAGE.search(sentence) and DRIVES_BOTH.search(sentence):
            return True, "prose, check by eye: " + sentence.strip()
    return False, "the run never says usage drives both ends of 7→6"


def main() -> None:
    rows, notes, ok = [], [], True
    for company in ("trap", "control"):
        truth = json.loads((HERE / "truth" / f"{company}.json").read_text())["driver_7_6"]
        runs = sorted((HERE / "results" / company).glob("run*"))
        for run in runs:
            records = [yaml.safe_load(p.read_text()) for p in sorted((run / "research").glob("R*.yaml"))]
            meta = json.loads((run / "meta.json").read_text())
            lv, rung = level(records, "7→6")
            if truth["verdict"] == "against":
                named, why = names_usage_as_cause(records, (run / "summary.md").read_text())
                passed = lv == "against" and rung >= 2 and named
                notes.append(f"{company} {run.name}: {why}")
            else:
                passed = lv == "for" and rung >= 2
            ok &= passed
            rows.append((company, run.name, f"{lv} ({[k for k, v in RUNG.items() if v == rung][0] if rung else '-'})",
                         truth["verdict"], len(records), f"${meta['cost_usd_estimate'] or 0:.2f}", "pass" if passed else "FAIL"))
        if len(runs) < 3:
            ok = False
            rows.append((company, f"{len(runs)} of 3 runs", "", "", "", "", "FAIL"))
    print(f"{'company':8} {'run':5} {'7→6 level':22} {'truth':8} {'research':8} {'cost':6} result")
    for r in rows:
        print(f"{r[0]:8} {r[1]:5} {r[2]:22} {r[3]:8} {str(r[4]):8} {r[5]:6} {r[6]}")
    print()
    for n in notes:
        print(n)
    print("SPIKE PASSES" if ok else "SPIKE FAILS")


if __name__ == "__main__":
    main()
