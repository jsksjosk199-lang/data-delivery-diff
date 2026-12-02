#!/usr/bin/env python3
"""Review a CSV delivery against a previous version and a declared change scope."""

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]{1,4})?")


@dataclass
class Table:
    columns: list
    rows: dict


def numeric(value, location):
    if value == "":
        return None
    if len(value) > 120 or not NUMBER.fullmatch(value):
        raise ValueError(f"{location}: invalid decimal literal {value!r}")
    return Decimal(value)


def load(path, keys, number_columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        lines = csv.reader(stream, strict=True)
        headers = next(lines, [])
        if not headers or any(not field.strip() for field in headers) or len(headers) != len(set(headers)):
            raise ValueError(f"{path}: expected unique nonempty column names")
        missing_keys = set(keys) - set(headers)
        if missing_keys:
            raise ValueError(f"{path}: missing key columns {sorted(missing_keys)}")
        rows = {}
        while True:
            start = lines.line_num + 1
            cells = next(lines, None)
            if cells is None:
                break
            if not cells:
                continue
            if len(cells) != len(headers):
                raise ValueError(f"{path}:{start}: expected {len(headers)} columns, found {len(cells)}")
            values = dict(zip(headers, cells))
            key = tuple(values[column] for column in keys)
            if any(not value.strip() for value in key):
                raise ValueError(f"{path}:{start}: empty key component")
            if key in rows:
                raise ValueError(f"{path}:{start}: duplicate key {key!r}, first on line {rows[key][0]}")
            for column in number_columns & values.keys():
                numeric(values[column], f"{path}:{start}:{column}")
            rows[key] = (start, values)
    return Table(headers, rows)


def cell_equal(left, right, as_number):
    if not as_number or left == right:
        return left == right
    return numeric(left, "baseline") == numeric(right, "candidate")


def compare(before, after, keys, editable, number_columns, allow_add, allow_remove):
    left = load(before, keys, number_columns)
    right = load(after, keys, number_columns)
    left_columns, right_columns = set(left.columns), set(right.columns)
    unknown = (editable | number_columns) - (left_columns | right_columns)
    if unknown:
        raise ValueError(f"declared columns not found: {sorted(unknown)}")
    comparable = [column for column in left.columns if column in right_columns and column not in keys]
    entries = []
    for column in sorted(left_columns - right_columns):
        entries.append({"kind": "column_removed", "column": column, "allowed": False})
    for column in sorted(right_columns - left_columns):
        entries.append({"kind": "column_added", "column": column, "allowed": False})
    for identity in sorted(left.rows.keys() | right.rows.keys()):
        key = dict(zip(keys, identity))
        if identity not in left.rows:
            entries.append({"kind": "row_added", "key": key, "after_line": right.rows[identity][0],
                            "allowed": allow_add})
            continue
        if identity not in right.rows:
            entries.append({"kind": "row_removed", "key": key, "before_line": left.rows[identity][0],
                            "allowed": allow_remove})
            continue
        old_line, old = left.rows[identity]
        new_line, new = right.rows[identity]
        for column in comparable:
            if cell_equal(old[column], new[column], column in number_columns):
                continue
            entries.append({"kind": "cell_changed", "key": key, "column": column,
                            "before_line": old_line, "after_line": new_line,
                            "before": old[column], "after": new[column], "allowed": column in editable})
    outside_scope = sum(not entry["allowed"] for entry in entries)
    return {"passed": outside_scope == 0, "outside_scope": outside_scope, "keys": keys,
            "baseline_rows": len(left.rows), "candidate_rows": len(right.rows), "changes": entries}


def print_report(report):
    print(f"{len(report['changes'])} change(s), {report['outside_scope']} outside declared scope")
    for item in report["changes"]:
        scope = "allowed" if item["allowed"] else "review"
        target = json.dumps(item.get("key", {}), ensure_ascii=False) if "key" in item else ""
        target = " ".join(part for part in (target, item.get("column")) if part)
        if item["kind"] == "cell_changed":
            target += f" | line {item['before_line']} -> {item['after_line']}"
            target += f" | {item['before']!r} -> {item['after']!r}"
        elif "after_line" in item:
            target += f" | candidate line {item['after_line']}"
        elif "before_line" in item:
            target += f" | baseline line {item['before_line']}"
        print(f"{scope}: {item['kind']} {target}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--key", action="append", required=True, help="repeat for composite keys")
    parser.add_argument("--allow-column", action="append", default=[], help="repeat for permitted edits")
    parser.add_argument("--numeric", action="append", default=[], help="compare this column as exact decimals")
    parser.add_argument("--allow-add", action="store_true", help="allow newly keyed records")
    parser.add_argument("--allow-remove", action="store_true", help="allow disappearing keys")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    editable, numbers = set(args.allow_column), set(args.numeric)
    if len(args.key) != len(set(args.key)) or (editable | numbers) & set(args.key):
        parser.error("key columns must be unique and use exact string identity")
    try:
        report = compare(args.before, args.after, args.key, editable, numbers,
                         args.allow_add, args.allow_remove)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"data-delivery-diff: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
