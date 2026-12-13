"""Write one data cut of a simulated company as raw source tables in a DuckDB file.

The sources are what the company's systems hold: billing (subscriptions, ARR changes, renewals), the CRM
(accounts and success calls), the product (events, weekly seat activity, experiment assignments), the
support tool (tickets), and the in-app survey (responses). A cut keeps only rows dated on or before its
last day, so a run's agent can't see later rows. The data team's dbt models build on these schemas.
"""

import pathlib

import duckdb
import numpy as np

import simulate as S

DATE = "DATE '1970-01-01' + CAST({} AS INTEGER)"
TS = "epoch_ms(CAST({} AS BIGINT) * 1000)"
ACCOUNT = "'A' || lpad(CAST(account + 1 AS VARCHAR), 5, '0')"


def _load(con: duckdb.DuckDBPyConnection, name: str, cols: dict, mask: np.ndarray, select: str, order: str) -> None:
    frame = {c: (v[mask] if isinstance(v, np.ndarray) else v) for c, v in cols.items()}
    con.register("frame", frame)
    con.execute(f"CREATE TABLE {name} AS SELECT {select} FROM frame ORDER BY {order}")
    con.unregister("frame")


def write(w: S.World, path: pathlib.Path, cut_k: int) -> dict:
    """Write rows dated through the last day of month cut_k. Returns row counts by table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    end_day = int(S.DAY0[cut_k + 1])  # first day after the cut
    end_ts = end_day * 86400
    t = w.tables
    con = duckdb.connect(str(path))
    for schema in ("billing", "crm", "product", "support", "survey"):
        con.execute(f"CREATE SCHEMA {schema}")

    sub = t["subscriptions"]
    _load(con, "billing.subscriptions",
          {"account": sub["account"], "month_end": S.DAY0[sub["k"] + 1] - 1, "paid_seats": sub["paid_seats"],
           "price_per_seat": sub["price_per_seat"], "arr": sub["arr"], "term_end": sub["term_end"]},
          sub["k"] <= cut_k,
          f"{DATE.format('month_end')} AS snapshot_month, {ACCOUNT} AS account_id, CAST(paid_seats AS INTEGER) AS paid_seats, "
          f"CAST(price_per_seat AS INTEGER) AS price_per_seat, CAST(arr AS INTEGER) AS arr, {DATE.format('term_end')} AS term_end",
          "snapshot_month, account_id")

    ch = t["arr_changes"]
    seq = np.arange(1, len(ch["day"]) + 1)
    _load(con, "billing.arr_changes",
          {"seq": seq, "account": ch["account"], "deal": ch["deal"], "day": ch["day"], "type": ch["type"],
           "channel": ch["channel"], "arr_change": ch["arr_change"], "seats_change": ch["seats_change"], "synced": ch["synced_ts"]},
          ch["day"] < end_day,
          "'CH' || lpad(CAST(seq AS VARCHAR), 6, '0') AS change_id, "
          "CASE WHEN deal >= 0 THEN 'D' || CAST(deal AS VARCHAR) END AS deal_id, "
          f"{ACCOUNT} AS account_id, {DATE.format('day')} AS change_date, type AS change_type, channel, "
          f"CAST(arr_change AS INTEGER) AS arr_change, CAST(seats_change AS INTEGER) AS seats_change, {TS.format('synced')} AS synced_at",
          "synced_at, change_id")

    rn = t["renewals"]
    _load(con, "billing.renewals",
          {"seq": np.arange(1, len(rn["day"]) + 1), **{c: rn[c] for c in ("account", "day", "seats_before", "seats_after", "arr_before", "arr_after", "outcome")}},
          rn["day"] < end_day,
          f"'RN' || lpad(CAST(seq AS VARCHAR), 6, '0') AS renewal_id, {ACCOUNT} AS account_id, {DATE.format('day')} AS renewal_date, "
          "CAST(seats_before AS INTEGER) AS seats_before, CAST(seats_after AS INTEGER) AS seats_after, "
          "CAST(arr_before AS INTEGER) AS arr_before, CAST(arr_after AS INTEGER) AS arr_after, outcome",
          "renewal_date, renewal_id")

    ac = t["accounts"]
    _load(con, "crm.accounts", ac, ac["created"] < end_day,
          f"{ACCOUNT} AS account_id, {DATE.format('created')} AS created_at, region, segment, channel AS acquisition_channel",
          "account_id")

    a = t["activities"]
    order = np.argsort(a["ts"], kind="stable")
    _load(con, "crm.activities", {"seq": np.arange(1, len(order) + 1), "account": a["account"][order], "ts": a["ts"][order]},
          a["ts"][order] < end_ts,
          f"'AC' || lpad(CAST(seq AS VARCHAR), 6, '0') AS activity_id, {ACCOUNT} AS account_id, "
          f"'success_call' AS activity_type, {TS.format('ts')} AS occurred_at",
          "occurred_at")

    ev = t["events"]
    keep = ev["ts"] >= S.DAY0[S.FIRST] * 86400  # product data starts January 2024
    order = np.argsort(ev["ts"], kind="stable")
    order = order[keep[order]]
    _load(con, "product.events",
          {"seq": np.arange(1, len(order) + 1), "account": ev["account"][order], "type": ev["type"][order], "ts": ev["ts"][order], "flow": ev["flow"][order]},
          ev["ts"][order] < end_ts,
          f"'EV' || lpad(CAST(seq AS VARCHAR), 6, '0') AS event_id, {ACCOUNT} AS account_id, type AS event_type, "
          f"{TS.format('ts')} AS occurred_at, flow AS onboarding_flow",
          "occurred_at")

    sw = t["seat_weeks"]
    week_end = S.WEEK_END[sw["week"]]
    _load(con, "product.seat_activity_weekly",
          {"account": sw["account"], "week_end": week_end, "paid": sw["paid_seats"], "active": sw["active_seats"]},
          week_end < end_day,
          f"{ACCOUNT} AS account_id, {DATE.format('week_end')} AS week_ending, CAST(paid AS INTEGER) AS paid_seats, "
          "CAST(active AS INTEGER) AS active_seats",
          "week_ending, account_id")

    ex = t["assignments"]
    _load(con, "product.experiment_assignments", ex, ex["ts"] < end_ts,
          f"{ACCOUNT} AS account_id, 'guided_onboarding_2025' AS experiment, variant, {TS.format('ts')} AS assigned_at",
          "assigned_at")

    tk = t["tickets"]
    order = np.argsort(tk["ts"], kind="stable")
    _load(con, "support.tickets", {"seq": np.arange(1, len(order) + 1), "account": tk["account"][order], "type": tk["type"][order], "ts": tk["ts"][order]},
          tk["ts"][order] < end_ts,
          f"'TK' || lpad(CAST(seq AS VARCHAR), 7, '0') AS ticket_id, {ACCOUNT} AS account_id, {TS.format('ts')} AS created_at, type AS ticket_type",
          "created_at")

    rs = t["responses"]
    order = np.argsort(rs["ts"], kind="stable")
    _load(con, "survey.responses", {"seq": np.arange(1, len(order) + 1), "account": rs["account"][order], "answer": rs["answer"][order], "ts": rs["ts"][order]},
          rs["ts"][order] < end_ts,
          f"'SR' || lpad(CAST(seq AS VARCHAR), 7, '0') AS response_id, {ACCOUNT} AS account_id, 'product_satisfaction' AS survey, "
          f"{TS.format('ts')} AS responded_at, CAST(answer AS INTEGER) AS answer",
          "responded_at")

    counts = {}
    for schema, table in con.execute("SELECT table_schema, table_name FROM information_schema.tables ORDER BY 1, 2").fetchall():
        counts[f"{schema}.{table}"] = con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchone()[0]
    con.close()
    return counts
