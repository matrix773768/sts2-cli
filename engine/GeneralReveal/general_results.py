"""Summarize the measured run and verify its external assets before committing."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

import torch
import numpy as np

from general_paths import ASSET,CLOCK,OUT,PREVIOUS,RAW,REPO,cutoff,open_pin,pin,read,save,sha
from general_model import DIRECT_DRAW,SAFE_DRAW_POWERS,SAFE_DRAW_RELICS
from general_runtime import Runtime,p

DOC=REPO/"docs"/"m1-rep-13-search-2-results.md"
CONTRACT=DOC.with_name("m1-rep-13-search-2-contract.md")


def source_rows(rows):
    groups=defaultdict(list)
    for row in rows:
        groups[row["split"],"SEARCH-1" if row["legacy"] else row["kind"]].append(row)
    return [[split,kind,len(z),len({r["seed"] for r in z}),
            *(sum(r["room"]==room for r in z) for room in ("Ordinary","Elite","Boss")),
            *(sum(r["category"]==c for r in z) for c in "ABC"),
            *(sum(r["coverage"][k] for r in z) for k in ("multiple_immediate","any_later","same_action_after_prefix"))]
           for (split,kind),z in sorted(groups.items(),key=lambda w:(w[0][0]=="dev",w[0]))]


def display(val):
    return "—" if val is None else f"{val:.3f}" if isinstance(val,float) else str(val)


def interval(vals):
    return "—" if vals is None else "["+", ".join(f"{v:.3f}" for v in vals)+"]"


def table(header,rows):
    def line(items):return "| "+" | ".join(display(a) for a in items)+" |"
    return "\n".join([line(header),line(["---"]*len(header)),*(line(r) for r in rows)])


def asset_summary(trace,ledger,cache):
    output={}
    for split,records in cache["records"].items():
        c=Counter(); c_f=Counter(); physical=0; physical_d=0; deaths=Counter()
        for x in records:
            for name,row in x["detail"].items():
                event=str(row["event"] or "无")
                v=row["kind"]+"/"+event
                c[v]+=1
                if name=="F":c_f[v]+=1
                c["law/"+row["code"]]+=1
            for f in x["folds"].values():
                for dest,(hp,won,_) in f.items():
                    assert all(h>=0 and (w or h==0) for h,w in zip(hp,won,strict=True))
                    deaths["R" if dest in x["actions"] else "D"]+=sum(not w for w in won)
                physical+=sum(len(f[name][0]) for name in x["actions"])
                physical_d+=sum(len(f[name][0]) for name in x["det"])
        used=torch.tensor([i for record in records for i in record["actions"].values()],dtype=torch.long)
        probability=cache["weights"][used,:,1].sum(1)
        output[split]=dict(roots=len(records),worlds=trace["worlds"][split],boundaries=sum(len(a["actions"]) for a in records),
                        D=sum(len(a["det"]) for a in records),physical_R=physical,physical_D=physical_d,
                        positive_known_draw=int((probability>0).sum()),
                        same_action_pairs=sum(a.get("same_action") is not None for a in records),deaths=dict(deaths),
                        labels=dict(c),actual_F=dict(c_f))
    support=Counter()
    for item in trace["roots"]:
        if item["split"]!="dev":continue
        packet=read(open_pin(item["recipe"]))
        for a in packet["routes"]:
            if a.get("card") not in DIRECT_DRAW:continue
            b=a["context"]["board"]
            move=next(r for r in a["context"]["actions"] if r["native"]==a["action"])
            if move["hand_slot"] is None:continue
            c=b["hand"][move["hand_slot"]]
            support["direct_draw_card"]+=1
            for k,_ in b["powers"]:
                if k not in SAFE_DRAW_POWERS:support["unreviewed_power/"+k]+=1
            for k,_ in b["relics"]:
                if k not in SAFE_DRAW_RELICS:support["unreviewed_relic/"+k]+=1
            if c["enchantments"] or c["replay"] or c["affliction"]!="None":support["dynamic_card_hooks"]+=1
            if b["choice"] is not None:support["pending_choice"]+=1
    return dict(split=output,accepted_new_conditional=sum(z["verified"] for z in ledger["roots"]),
                dev_audited_card_support=dict(support),
                scanned=ledger["scanned"],failures=ledger["failures"],roots=source_rows(trace["roots"]),
                verified=ledger["verified"],attempts=ledger["attempted"],production_wall=ledger["wall"])


def error_row(identity,values):
    return [identity,*(values.get("abs",{}).get(key) for key in ("rmse","mae","bias")),
        values.get("rr",{}).get("rmse"),values.get("rr_order"),values.get("rd",{}).get("rmse"),
        values.get("rd_order"),values.get("rd",{}).get("bias")]


def fit_tables(data,fit):
    steps=[]
    for s,arm in data["independent"].items():
        for name,v in arm.items():
            raw=fit["curve"].get(s,{}).get(name,[None]*3)
            m=v["errors"]["all"]
            steps.append([s,name,*raw,m["abs"]["rmse"],m["rr"]["rmse"],m["rd"]["rmse"]])
    digest=[]
    policies=[]
    heads={"R0-old":data["R0_old"]["holdout"],
           **{k:data["independent"][str(v["step"])][k] for k,v in data["compare"].items()}}
    for k,a in heads.items():
        tag=k if k=="R0-old" else f"{k}/{data['compare'][k]['step']}"
        for x in ("all","Ordinary","Elite","Boss","near_2HP","high_noise","same_action_delayed"):
            if x in a["errors"]:digest.append(error_row(tag+" "+x,a["errors"][x]))
        for x in ("RR","RR/Hard","RR/no_D","same_action_delayed","one_immediate_vs_delay","gate/0","gate/1","gate/2"):
            if x not in a["policies"]:continue
            r=a["policies"][x]
            policies.append([tag,x,r["n"],r["change"],r["gain"],interval(r["ci"]),r["rescue"],r["added"],r["potion"]])
    return [table(["步","臂","训练 abs","训练 RR","训练 RD","复评 abs RMSE","复评 RR RMSE","复评 RD RMSE"],steps),
            table(["模型 / 分层","绝对 RMSE","绝对 MAE","绝对偏差","RR RMSE","RR方向","RD RMSE","RD方向","RD偏差"],digest),
            table(["模型","候选合同","根","改选根","减损 HP/根","世界聚类 95%","救回","新增死亡","药水变化"],policies)]


def battle_rows(battle):
    quality=[]
    speed=[]
    for name,x in battle.get("arms",{}).items():
        for panel,b in x["panels"].items():
            main=b["partitions"].get(panel,{})
            n=b["verified"]
            c=main.get("counts",{})
            r=c.get("eligible",0)
            speed.append([name,panel,f'{n}/{b["planned"]}',r,c.get("released"),b["wall"],n/b["wall"],
                         b["cpu"]/max(n,1),c.get("r_ns",0)/r/1e6 if r else None,c.get("head_ns",0)/r/1e6 if r else None])
            for key,t in b["partitions"].items():
                if key in ("Weak","Strong"):continue
                count=t["counts"]
                quality.append([name,key,t["n"],t["baseline_loss"],t["loss"],t["win"],count["dead"],
                                t["mean"],interval(t["ci95"]),count["rescue"],count["added"],t["potions"],count["changed"]])
    return [table(["模型","分项","战斗","原净损","净损","胜率","死亡","净减损","世界聚类 95%","救回","新增死亡","药水/场","改选战斗"],quality),
            table(["模型","面板","独立核验","R 境界","释放","墙钟秒","场/秒","CPU 秒/场","R 评分 ms","R 头 ms"],speed)]


def summarize():
    ledger=read(OUT/"production-main.json")
    trace=read(OUT/"features-main.json")
    cache=torch.load(open_pin(trace["binary"]),map_location="cpu",weights_only=False)
    fit=read(OUT/"fit-primary.json")
    data=read(OUT/"offline.json")
    battle=read(OUT/"battle.json") if (OUT/"battle.json").exists() else {}
    diag=read(OUT/"diagnostics.json") if (OUT/"diagnostics.json").exists() else {}
    gate=read(OUT/"gate-final.json")
    assets=asset_summary(trace,ledger,cache)
    with np.load(open_pin(data["trace"])) as indices:
        seen=np.bincount(indices["indices"].ravel(),minlength=assets["split"]["train"]["roots"])
    exposure=dict(mean=float(seen.mean()),quantiles=[float(t) for t in np.quantile(seen,[0,.5,.95,1])],
                  unique=int(np.count_nonzero(seen)))
    save(OUT/"dataset-ledger.json",assets)
    summary_out=dict(assets=assets,gate=dict(params=gate["params"],cuda=gate["cuda"],roots=len(gate["rows"]),
                                             target_variants=gate["target_variants"]),scope=diag.get("latency",{}).get("summary"),
                     training=dict(steps=data["steps"],samples=data["samples"],size=len(cache["records"]["train"]),presentations=exposure,
                                   exposures=data["root_exposures"],fit_seconds=data["seconds"],cache_seconds=data["cache_seconds"]),
                     menu_gate=dict(chosen=data["chosen"],gate=data["gate"],admitted=data["admitted"],compare=data["compare"]),
                     battle={k:{j:{a:v for a,v in panel.items() if a!="files"} for j,panel in x["panels"].items()}
                             for k,x in battle.get("arms",{}).items()})
    save(OUT/"summary.json",summary_out)
    body=["# REP-13-SEARCH-2 量化账本","",
        "净战损为入口 HP 减实结终局 HP，减损为对照与实验的配对净战损差。固定菜单的死亡数是独立条件世界的路线翻转，实战死亡数是实际战斗。","",
        "## 数据覆盖","",table(["split","来源","根","世界","普通","精英","Boss","A","B","C","多个立即揭晓","有后段屏障","同动作延迟"],assets["roots"]),"",
        "跨数据行的世界量可能重叠。各 split 去重世界、条件续战、R 标签动作类别与概率掩码见 [数据账本](dataset-ledger.json)。","",
        "## 匹配训练和固定菜单独立复评","",
        "训练损失为最后 128 步均值，使用 8 HP 缩放。独立复评误差使用 HP。方向为真实差值非零的候选对上的方向一致率。主批选点和门槛冻结后才计算独立复评。","",
        *[t+"\n" for t in fit_tables(data,fit)],
        "立即/延迟同卡比较要求公开卡事实、目标一致且该卡在对应两手牌均唯一。RR/no_D 只含已采得至少两个 R 的无 D 根。","",
        "## 原生 Hard / Natural 实战或影子","",
        "Hard 整体按 Elite/Boss 固定等权。R 评分成本为合格窄门查询的平均毫秒，含公开编码。战斗吞吐包含独立重放。","",
        *[t+"\n" for t in battle_rows(battle)]]
    (OUT/"metrics.md").write_text("\n".join(body).rstrip()+"\n",encoding="utf8",newline="\n")
    print("summarized",assets["split"]["train"]["roots"],assets["split"]["dev"]["roots"],data["steps"])


def external_refs(packets):
    found={}
    def walk(item):
        if isinstance(item,dict):
            if "path" in item and "sha256" in item:
                key=item["path"]
                assert key not in found or found[key]["sha256"]==item["sha256"],key
                found[key]=item
            else:
                for v in item.values():walk(v)
        elif isinstance(item,list):
            for v in item:walk(v)
    for packet in packets:walk(packet)
    return found


def archive():
    assert time()<cutoff("deadline"),"absolute deadline reached"
    docs=[CONTRACT,DOC]
    status=[read(j) for j in sorted((OUT/"jobs").glob("*.json"))]
    assert status and all(q["active_after"]==0 for q in status)
    ledgers=sorted(q for q in OUT.glob("*") if q.is_file() and q.name!="archive.json")
    packets=[read(q) for q in ledgers if q.suffix==".json"]
    immutable=dict(s1_binary=read(PREVIOUS/"build.json")["binary"],fixture=read(PREVIOUS/"fixture-build.json")["binary"],
                   first_act_source=read(OUT/"development-policy.json")["teacher"],branch_proof=pin(p.AUDIT))
    with Runtime() as rt:
        immutable["frozen_identity"]=rt.identity
        immutable["conditional"]=pin(rt.conditional_proof)
        immutable["physical"]=pin(rt.physical_proof)
    ancestry=[]
    for producer in ("pilot","main"):
        progress=read(OUT/f"production-{producer}.json")
        for record in progress["files"]:
            doc=read(open_pin(record["file"]))
            ancestry.extend(external_refs([doc]).values())
    raw=external_refs([*packets,immutable,ancestry,[pin(RAW/q["log"]) for q in status]])
    def verify(ref):
        assert time()<cutoff("deadline"),"asset verification passed deadline"
        return open_pin(ref)
    with ThreadPoolExecutor(6) as ex:
        checked=sum(1 for _ in ex.map(verify,raw.values()))
    save(OUT/"assets.json",dict(verified=checked,external=[raw[k] for k in sorted(raw)],immutable=immutable,
                                raw_root=RAW.relative_to(ASSET).as_posix(),initial_base="2cf0f1952e7f431af452ccdda3711a0c7f67aa62"))
    now=datetime.now().astimezone()
    jobs={q.name:sha(q) for q in sorted((OUT/"jobs").glob("*.json"))}
    d=dict(clock=CLOCK,finished=now.isoformat(),elapsed=time()-cutoff("start"),
           report=sha(docs[1]),contract=sha(docs[0]),
           ledger={f.name:sha(f) for f in ledgers}|{"assets.json":sha(OUT/"assets.json")},jobs=jobs,
           verifier=dict(external=checked,native_tree_active=0),scope=read(OUT/"summary.json")["menu_gate"])
    save(OUT/"archive.json",d)
    print("archive",checked,len(jobs),d["elapsed"])


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("mode",choices=("summarize","archive"))
    args=parser.parse_args()
    (summarize if args.mode=="summarize" else archive)()
