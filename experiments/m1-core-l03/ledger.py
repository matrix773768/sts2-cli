from pathlib import Path
import gzip
import json
from analyze import E
def elapsed(p):
    return sum(json.loads(line)["wall"] for line in gzip.open(p))
runs={p.relative_to(E).as_posix():elapsed(p) for p in E.rglob("*.jsonl.gz")}
battles={p.relative_to(E).as_posix():elapsed(p) for p in E.rglob("natural*.gz")}
panels=dict(first=[36.57,36.00,13.31,3.51,57.06,48.58,40.86,7.13],
            refreshed_v2=[74.92,95.29],final_v2=[26.76,48.81])
replay=sum(r["wall"] for r in json.loads((E/"final/replay.json").read_bytes()))
measured=(sum(runs.values())+sum(battles.values())+sum(map(sum,panels.values()))+replay)/60
result=dict(run_worker_seconds=runs,natural_root_worker_seconds=battles,synthetic_arm_seconds=panels,
            replay_seconds=replay,measured_campaign_worker_minutes=measured,
            cold_compiler_jobs=2,compiler_allowance_worker_minutes=16,setup_and_validation_allowance_worker_minutes=10,
            misc_failed_starts_reporting_and_checks_allowance_worker_minutes=12,
            accounted_worker_minutes=measured+38,hard_limit_worker_minutes=90,
            accounting="Measured arm wall seconds per serial Rust/Python pipeline, summed even across overlapping campaigns. Cold + incremental builds charged separately including both compiler slots. Allowances are estimates, not CPU-meter readings.")
assert result["accounted_worker_minutes"]<90
(E/"ledger.json").write_text(json.dumps(result,indent=1))

