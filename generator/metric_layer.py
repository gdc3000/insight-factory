"""Query a company's metric layer through MetricFlow's Python engine.

Usage: python generator/metric_layer.py <dbt project dir> <warehouse file> <request json>

The request names metrics with their grain, and a date range. The script runs `dbt parse`, so the
project's metric files are current, then prints {metric: {period: value}} as JSON. It runs as its own
process because dbt's adapter registry is global, so one process serves one project and warehouse.
"""

import datetime
import json
import os
import pathlib
import subprocess
import sys

DBT_ENV = {"DBT_SEND_ANONYMOUS_USAGE_STATS": "false", "DO_NOT_TRACK": "1"}


def dbt(project: pathlib.Path, warehouse: pathlib.Path, *args: str) -> None:
    env = {**os.environ, **DBT_ENV, "IF_WAREHOUSE": str(warehouse)}
    exe = pathlib.Path(sys.executable).parent / "dbt"
    out = subprocess.run([str(exe), *args, "--profiles-dir", ".", "--project-dir", "."], cwd=project, env=env,
                         capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"dbt {' '.join(args)} failed in {project}:\n{out.stdout[-3000:]}\n{out.stderr[-2000:]}")


def _cell(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.isoformat()[:10]
    return v


def query(project: pathlib.Path, warehouse: pathlib.Path, request: dict) -> dict:
    """Values for each metric at its grain, keyed by period start (YYYY-MM-DD).

    With "group_by" (such as ["account"]), each metric comes back as {"columns": [...], "rows": [[...]]}, one row per
    period and group. With "dimensions" (such as ["account", "account__segment"]), the result also holds "_dimensions":
    the distinct values of those dimensions, with no metric.
    """
    os.environ.update(DBT_ENV)
    os.environ["IF_WAREHOUSE"] = str(warehouse)
    dbt(project, warehouse, "parse")
    from dbt_metricflow.cli.cli_configuration import CLIConfiguration
    from metricflow.engine.metricflow_engine import MetricFlowQueryRequest

    cfg = CLIConfiguration()
    cfg.setup(dbt_profiles_path=project, dbt_project_path=project, configure_file_logging=False)
    start = datetime.datetime.fromisoformat(request["start"])
    end = datetime.datetime.fromisoformat(request["end"])
    group_by = list(request.get("group_by") or [])
    out = {}
    for metric, grain in (request.get("metrics") or {}).items():
        dim = f"metric_time__{grain}"
        res = cfg.mf.query(MetricFlowQueryRequest.create(metric_names=[metric], group_by_names=[dim, *group_by], order_by_names=[dim],
                                                         time_constraint_start=start, time_constraint_end=end))
        if group_by:
            cols = list(res.result_df.column_names)
            out[metric] = {"columns": cols, "rows": [[_cell(v) for v in row] for row in res.result_df.rows]}
        else:
            out[metric] = {row[0].date().isoformat(): (None if row[1] is None else float(row[1])) for row in res.result_df.rows}
    if request.get("dimensions"):
        res = cfg.mf.query(MetricFlowQueryRequest.create(metric_names=[], group_by_names=list(request["dimensions"])))
        out["_dimensions"] = {"columns": list(res.result_df.column_names), "rows": [[_cell(v) for v in row] for row in res.result_df.rows]}
    return out


if __name__ == "__main__":
    project, warehouse, req = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), json.loads(sys.argv[3])
    print(json.dumps(query(project, warehouse, req)))
