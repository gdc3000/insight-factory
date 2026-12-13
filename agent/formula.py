"""The tree's formula language, the same one the views parse (web/src/model/load.js).

A formula is an expression over node refs ({5}, or {1}[-12] for node 1 twelve months earlier), metric
names, numbers, + - * / and parentheses, and a postfix % that divides by 100. Values are in each
metric's display units: $M for usd, percent for pct.
"""

import re

TOKEN = re.compile(r"\s*(?:\{(\d+)\}(?:\[(-?\d+)\])?|([a-z_][a-z0-9_]*)|(\d+(?:\.\d+)?)|([-+*/()%]))")


def tokenize(src: str) -> list[dict]:
    out, s, pos = [], src.strip(), 0
    while pos < len(s):
        m = TOKEN.match(s, pos)
        if not m or m.end() == pos:
            raise ValueError(f"Can't read the formula from {s[pos:]!r}.")
        pos = m.end()
        if m[1]:
            out.append({"t": "node", "n": int(m[1]), "lag": int(m[2]) if m[2] else 0})
        elif m[3]:
            out.append({"t": "metric", "name": m[3]})
        elif m[4]:
            out.append({"t": "num", "v": float(m[4])})
        else:
            out.append({"t": "op", "v": m[5]})
    return out


def parse(src: str) -> dict:
    tokens, i = tokenize(src), 0

    def peek_op(v):
        return i < len(tokens) and tokens[i]["t"] == "op" and tokens[i]["v"] == v

    def expr():
        nonlocal i
        a = term()
        while peek_op("+") or peek_op("-"):
            o = tokens[i]["v"]
            i += 1
            a = {"t": "bin", "o": o, "a": a, "b": term()}
        return a

    def term():
        nonlocal i
        a = factor()
        while peek_op("*") or peek_op("/"):
            o = tokens[i]["v"]
            i += 1
            a = {"t": "bin", "o": o, "a": a, "b": factor()}
        return a

    def factor():
        nonlocal i
        a = primary()
        if peek_op("%"):
            i += 1
            a = {"t": "pct", "a": a}
        return a

    def primary():
        nonlocal i
        if i >= len(tokens):
            raise ValueError("The formula ends too soon.")
        if peek_op("("):
            i += 1
            a = expr()
            if not peek_op(")"):
                raise ValueError("A parenthesis isn't closed.")
            i += 1
            return a
        if peek_op("-"):
            i += 1
            return {"t": "neg", "a": factor()}
        tok = tokens[i]
        if tok["t"] == "op":
            raise ValueError(f"Unexpected {tok['v']!r}.")
        i += 1
        return tok

    tree = expr()
    if i != len(tokens):
        raise ValueError(f"Unexpected {tokens[i].get('v', tokens[i])!r} after a complete formula.")
    return tree


def terms(src: str) -> list[int]:
    """The nodes a formula adds up from: node refs with no lag, in order of first use."""
    out = []
    for t in tokenize(src):
        if t["t"] == "node" and not t["lag"] and t["n"] not in out:
            out.append(t["n"])
    return out


def refs(src: str) -> tuple[set[int], set[str]]:
    """Every node (lagged or not) and every metric name a formula reads."""
    toks = tokenize(src)
    return {t["n"] for t in toks if t["t"] == "node"}, {t["name"] for t in toks if t["t"] == "metric"}


def shift(month: str, k: int) -> str:
    y, m = map(int, month.split("-"))
    i = y * 12 + (m - 1) + k
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def evaluate(tree: dict, month: str, node_value, metric_value, over: dict | None = None):
    """The formula's value at month (YYYY-MM), or None when an input is missing. node_value(n, month) and
    metric_value(name, month) return display-unit values or None. over replaces unlagged node values."""
    over = over or {}

    def ev(e):
        t = e["t"]
        if t == "num":
            return e["v"]
        if t == "node":
            if e["lag"]:
                return node_value(e["n"], shift(month, e["lag"]))
            return over[e["n"]] if e["n"] in over else node_value(e["n"], month)
        if t == "metric":
            return metric_value(e["name"], month)
        if t == "pct":
            a = ev(e["a"])
            return None if a is None else a / 100
        if t == "neg":
            a = ev(e["a"])
            return None if a is None else -a
        a, b = ev(e["a"]), ev(e["b"])
        if a is None or b is None:
            return None
        if e["o"] == "+":
            return a + b
        if e["o"] == "-":
            return a - b
        if e["o"] == "*":
            return a * b
        return None if b == 0 else a / b

    return ev(tree)
