"""Write the metric values the views chart, from the latest run's warehouse.

    uv run agent/export_metrics.py trap        write trees/trap/metrics/<name>.json

Run it after a run's approvals. It queries every metric the approved tree uses (each node's metric and the metrics
its formulas read) through MetricFlow on the latest run's data and writes one JSON file per metric: its label, type,
format, unit, grain, the model and source tables it reads, its definition, its values from January 2024, and, for
a metric over a trailing window, the monthly series the unusual-move rule runs on. Each file also records how many
months at the end of a data cut aren't complete yet, so the views stop there at every cut. The latest run's values
serve every earlier step, since a later run adds months and restates none.
"""

import argparse
import json
import pathlib
import re
import shutil
import sys
import tempfile

import yaml

import formula as F
import tree as T
from session import ROOT, RUNS, Session, complete_through, metric_measures

HIDDEN = ("config", "label")  # presentation fields, shown elsewhere in the views


def models_and_tables(company: str, measures: set[str]) -> tuple[str, str]:
    """The dbt models a metric's measures come from, and the source tables those models read."""
    dbt = ROOT / "companies" / company / "dbt" / "models"
    by_measure = {}
    for sm in yaml.safe_load((dbt / "semantic_models.yml").read_text())["semantic_models"]:
        model = re.search(r"ref\('([^']+)'\)", sm["model"])[1]
        for m in sm.get("measures") or []:
            by_measure[m["name"]] = model
    models = sorted({by_measure[m] for m in measures if m in by_measure})
    tables = []
    for model in models:
        sql = (dbt / "marts" / f"{model}.sql").read_text()
        for a, b in re.findall(r"source\('([^']+)',\s*'([^']+)'\)", sql):
            if f"{a}.{b}" not in tables:
                tables.append(f"{a}.{b}")
    return ", ".join(models), ", ".join(tables)


def definition_text(d: dict) -> str:
    return yaml.safe_dump([{k: v for k, v in d.items() if k not in HIDDEN}], sort_keys=False, allow_unicode=True, width=110).rstrip()


def series_from(s: dict, first: str) -> dict:
    return {ym: round(v, 6) for ym, v in sorted(s.items()) if v is not None and ym >= first}


def export(company: str, root: pathlib.Path) -> list[str]:
    log = T.Log(root)
    run = max(r["run"] for r in log.runs)
    session = Session(company, run, pathlib.Path(tempfile.mkdtemp(prefix="if-export-")), root=root)
    values = session.node_values()
    names, monthly = [], {}
    for n, x in sorted(session.state.nodes.items()):
        if x.get("metric") and x["metric"] not in names:
            names.append(x["metric"])
            twin = values.twins.get(n, x["metric"])
            if twin != x["metric"]:
                monthly[x["metric"]] = twin
        for name in sorted(F.refs(x["formula"])[1]) if x.get("formula") else []:
            if name not in names:
                names.append(name)
    out = root / "metrics"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for name in names:
        d = session.approved[name]
        meta = d["config"]["meta"]
        model, tables = models_and_tables(company, metric_measures(name, session.approved))
        through = RUNS[run]["through"]
        rec = {"name": name, "label": d.get("label", name), "type": d["type"], "format": meta["format"], "unit": meta.get("unit", ""),
               "grain": meta["grain"], "model": model, "tables": tables, "definition": definition_text(d),
               "incomplete_months": T.mi(through) - T.mi(complete_through(d, through)),
               "values": series_from(values.series.get(name, {}), T.MONTH_ONE)}
        if name in monthly:
            rec["monthly"] = series_from(values.series.get(monthly[name], {}), T.MONTH_ONE)
        (out / f"{name}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    return names


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("company", choices=["trap", "control"])
    ap.add_argument("--root", type=pathlib.Path, help="the tree's folder (default trees/<company>)")
    a = ap.parse_args()
    root = a.root or ROOT / "trees" / a.company
    names = export(a.company, root)
    print(f"{a.company}: wrote {len(names)} metrics to {root / 'metrics'}: {', '.join(names)}", file=sys.stderr)


if __name__ == "__main__":
    main()
