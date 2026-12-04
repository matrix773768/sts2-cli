"""Time-based partial archive, independent of training, rollout and selection loops."""
from identity import *
from collections import Counter

def state():
    result={}
    for gen in ("g1","g2"):
        for split in ("train","dev","hold"):
            paths=list((DATA/(gen+"-index")/split).glob("*.json"))
            if not paths:continue
            count=Counter()
            for p in paths:count.update(read(p)["counts"])
            result[gen+"-"+split]=dict(shards=len(paths),counts=count)
    return result

def partial():
    s=state();now=datetime.now().isoformat(timespec="seconds")
    status=dict(epoch=time.time(),local=now,production=s,training={},final_sealed=(OUT/"final-seal.json").exists(),
                single_verified=(OUT/"final-battle-native.json").exists(),whole_matched=None)
    for p in OUT.glob("*-curve.json"):
        z=read(p);status["training"][p.stem]=z["rows"][-1]["step"]
    panel=OUT/"final-runs-metrics.json"
    if panel.exists():status["whole_matched"]=read(panel)["arms"]["A"]["n"]
    write(OUT/"reserve-status.json",status)
    if not (REPO/"docs/m1-rep-12b1-results.md").exists():
        rows=["# REP-12B.1　阶段归档","","截至 "+now+"，已实际提交的经验如下。","","| 分区 | 世界 | 已决战斗 | 实际 C |","|---|---:|---:|---:|"]
        for k,v in s.items():
            c=v["counts"];rows.append(f"| {k} | {c['worlds']:,} | {c['fights']:,} | {c['C']:,} |")
        rows+=["","已写入检查点的优化步数载于[阶段账本](../experiments/m1-rep-12b-night/reserve-status.json)。完整开发消融与归档验收以对应的正式统计文件为准。"]
        (REPO/"docs/m1-rep-12b1-results.md").write_text("\n".join(rows)+"\n",encoding="utf8")
    if not (REPO/"docs/m1-rep-12b-night-results.md").exists():
        rows=["# REP-12B 夜间阶段归档","","截至 "+now+"，独立确认状态如下。","",
              f"- 策略封存{'已完成' if status['final_sealed'] else '未完成'}。",
              f"- 全面板单场原生重放{'已完成' if status['single_verified'] else '未完成'}。",
              f"- 已归档完整第一幕共同世界数为 {status['whole_matched'] or 0:,}。","",
              "尚未写入已核验面板的结果不作能力结论。[阶段记录](../experiments/m1-rep-12b-night/reserve-status.json)"]
        (REPO/"docs/m1-rep-12b-night-results.md").write_text("\n".join(rows)+"\n",encoding="utf8")

if __name__=="__main__":
    if len(sys.argv)>1:partial()
    else:
        while time.time()<GATE-90:time.sleep(min(45,GATE-90-time.time()) if time.time()<GATE-90 else 0)
        partial();print("archive reserve opened",flush=True)
