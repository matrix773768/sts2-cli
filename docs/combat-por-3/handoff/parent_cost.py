"""Recompute historical POR-2 counters from the project's cost.csv, offline."""
import argparse
import csv
import json
import math
from pathlib import Path


def audit(path):
    rows = {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            arm = row["arm"]
            if row["panel"] != "AF" or arm not in ("Safe", "I", "II"):
                continue
            if arm in rows:
                raise ValueError("duplicate AF arm " + arm)
            fields = "worlds units roots lt_edges stepsOpen cRows rt_sideSteps rt_plannedSteps"
            counts = {k: int(row[k]) for k in fields.split()}
            if min(counts.values()) < 0 or min(counts[k] for k in ("units","roots","worlds")) == 0:
                raise ValueError("invalid counts")
            cpu = float(row["cpu"])
            if not math.isfinite(cpu) or cpu <= 0:
                raise ValueError("invalid CPU time")
            n = counts["units"]
            rows[arm] = dict(counts, cpu_ms_fight=round(cpu*1000/n, 4),
                             open_fight=round(counts["stepsOpen"]/n, 4),
                             c_rows_fight=round(counts["cRows"]/n, 4))
    if set(rows) != {"Safe", "I", "II"}:
        raise ValueError("missing AF rows")
    if len({(r["worlds"], r["units"]) for r in rows.values()}) != 1:
        raise ValueError("different panel sizes")
    a, b = rows["I"], rows["II"]
    if b["rt_sideSteps"] + b["rt_plannedSteps"] != b["stepsOpen"]:
        raise ValueError("unbalanced native transitions")
    change = {k:round(100*(b[k]/a[k]-1),4) for k in ("lt_edges","stepsOpen","cRows")}
    return dict(AF=rows, II_vs_I_pct=change,
                II_side_pct=round(100*b["rt_sideSteps"]/b["stepsOpen"],4))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    report = audit(args.csv)
    print(json.dumps(report, sort_keys=True, indent=2))
    if args.check:
        ref = json.loads(Path(__file__).with_name("reference.json").read_text(encoding="utf-8"))
        if ref != report:
            raise SystemExit("Historical counters differ. Verify the POR-2 revision.")
