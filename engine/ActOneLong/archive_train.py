"""Collect actual training blocks, development-selected weights and the compute ledger."""
import json,platform,statistics
from datetime import datetime,timezone,timedelta
from contract import *
def stamp(x):return datetime.fromtimestamp(x,timezone(timedelta(hours=8))).isoformat(timespec="seconds")
def main():
    from train_scale import torch
    before=read(OUT/"frozen-before.json");after=pins();assert before==after
    save(OUT/"frozen-after.json",after)
    history=read(prior.OUT/"B-XL-curve.json")
    curve=read(OUT/"B-XL-curve.json")
    assert curve[:len(history)]==history
    rows=curve[len(history):];end=rows[-1]["step"]
    assert [r["step"] for r in rows]==list(range(33024,end+1,256))
    records=[json.loads(line) for line in (LOG/"boundaries.jsonl").read_text(encoding="utf8").splitlines()]
    actual={r["step"]:r for r in records}
    assert sorted(actual)==[r["step"] for r in rows]
    save(OUT/"block-timings.json",list(actual.values()))
    spec=read(OUT/"sealed.json");trace=read(OUT/"training-end.json")
    save(OUT/"model-index.json",dict(base="566b049",common_initial=parent()["common_initial"],parameters=parent()["parameters"],
         architecture=parent()["architecture"],combat=parent()["combat"],outside=parent()["outside"],binaries=parent()["binaries"],
         source_latest=parent()["checkpoints"]["B-XL/latest"],frozen_best=parent()["checkpoints"]["B-XL/best"],
         interval_best=spec["index"]["C"],all_time_best=spec["index"]["all-time-best"],latest=spec["index"]["D"],
         fixed={k:spec["index"]["step-"+k] for k in spec["groups"]["milestone"]},index=spec["index"]))
    first=records[0]["epoch"]-records[0]["wall_seconds"];stage=read(OUT/"panel-clock.json")
    times=[r["wall_seconds"] for r in actual.values()]
    save(OUT/"compute.json",dict(budget_minutes=165,minimum_reserve_minutes=20,started=stamp(BEGIN),hard_deadline=stamp(END),
        training_first_window=stamp(first),training_end=stamp(trace["finished"]),training_status=trace["outcome"],
        planned_gate=stamp(CUTOFF),seconds_remaining_when_training_finished=END-trace["finished"],start_step=32768,end_step=end,
        new_updates=end-32768,samples=(end-32768)*96,actual_256_windows=len(rows),actual_window_seconds=dict(min=min(times),
        median=statistics.median(times),max=max(times),sum=sum(times)),core_train_dev_seconds=sum(r["seconds"] for r in rows),
        block_ledger=assets.entry(LOG/"boundaries.jsonl"),panels=stage,training_device=torch.cuda.get_device_name(),
        torch_version=str(torch.__version__),platform=platform.platform(),training_resources="One GPU; no concurrent natural collection, encoding or evaluation until training finished.",
        confirm_native_runs=read(OUT/"confirm.json")["actual_runs"],fixed_native_runs=read(OUT/"milestone.json")["actual_runs"],
        native_worker_seconds={k:read(OUT/(k+".json"))["worker_seconds"] for k in stage},
        post_training_cache_audit_seconds=read(OUT/"source-audit.json")["seconds"],elapsed_to_archive_seconds=now()-BEGIN))
if __name__=="__main__":main()
