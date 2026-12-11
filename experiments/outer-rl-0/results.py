"""Assemble shareable curve data and paired capability tables from sealed panels."""
from collections import Counter, defaultdict
import csv
import numpy as np
from analyze import compare, extract, write
from rl_backend import HERE, JOB, read


def diversity(rows):
    omit={"StrikeIronclad","DefendIronclad","Bash","AscendersBane"}
    decks=[Counter(c for c,level in r["deck"] if c not in omit) for r in rows if r["resolved"]]
    rng=np.random.default_rng(419600)
    distances=[]
    if len(decks)>1:
        for i,offset in zip(rng.integers(len(decks),size=2048),rng.integers(1,len(decks),size=2048)):
            left,right=decks[i],decks[(i+offset)%len(decks)]
            union=sum((left|right).values())
            distances.append(1-sum((left&right).values())/union if union else 0.)
    return dict(pairs=len(distances),mean_multiset_jaccard_distance=np.mean(distances) if distances else None,
                exclude=sorted(omit))


def reward_comparison(rows):
    book=[r["ledger"] for r in rows if r["resolved"]]
    p,g=np.asarray([b["R"] for b in book]).T
    return dict(progress_sd=float(p.std()),aux_mean=float((g-p).mean()),aux_sd=float((g-p).std()),
        correlation=float(np.corrcoef(p,g)[0,1]) if p.std() and g.std() else None,
        upgrade_component=.02*np.mean([min(b["U"],5) for b in book]),
        relic_component=.02*np.mean([min(b["N"],6) for b in book]),
        damage_component=-.10*np.mean([min(b["D"],1.5) for b in book]))


def production_divergence(generation):
    left,_=extract(f"train-P{generation}")
    right,_=extract(f"train-G{generation}")
    count=resolved=0
    by_kind=Counter()
    witnesses=[]
    for p,g in zip(left,right,strict=True):
        assert p["seed"]==g["seed"]
        if not (p["resolved"] and g["resolved"]):
            continue
        resolved+=1
        if p["choices"]==g["choices"]:
            continue
        count+=1
        for a,b in zip(p["choices"],g["choices"]):
            if a==b:
                continue
            assert a[:5]==b[:5] and a[5]!=b[5],(p["seed"],a,b)
            by_kind[f"act{a[1]}/{a[3]}"]+=1
            if len(witnesses)<3:
                witnesses.append(dict(seed=p["seed"],p=a,g=b,outcome=[p["status"],g["status"]]))
            break
    return dict(assigned=len(left),resolved_pairs=resolved,different_outside_actions=count,first_changes=by_kind,witnesses=witnesses)


def curves():
    active=read(JOB/"selected.json")["generation"]
    rows=[]
    for gen in range(1,active+1):
        for arm in ("P","G"):
            name=f"{arm}{gen}"
            checkpoint=read(JOB/"checkpoints"/(name+".json"))
            base=checkpoint["baseline"]
            epoch=checkpoint["epochs"][-1]
            train_rows,tr=extract(checkpoint["block"])
            shaping=reward_comparison(train_rows)
            _,dev=extract("dev-"+name)
            rows.append(dict(generation=gen,arm=arm,train_worlds=tr["resolved"],decisions=checkpoint["decisions"],
                updates=checkpoint["updates"],train_reward=tr["reward_means"]["F"]+tr["reward_means"]["B"]
                    if arm=="P" else np.mean([r["ledger"]["R"][1] for r in train_rows if r["resolved"]]),
                train_clear1=tr["means"]["clear1"],train_clear2=tr["means"]["clear2"],dev_clear1=dev["means"]["clear1"],
                dev_clear2=dev["means"]["clear2"],dev_wins=dev["wins"],dev_n=dev["resolved"],baseline_rmse=base["rmse"],
                rmse=epoch["rmse"],baseline_ev=base["explained_variance"],ev=epoch["explained_variance"],
                kl=epoch["kl"],entropy=epoch["entropy"],clip_fraction=epoch["clip_fraction"],
                mean_grad_norm=epoch["mean_grad_norm"],greedy_changed=epoch["greedy_changed"],overrides=tr["overrides"],
                sample_override_fraction=tr["overrides"]/max(1,tr["sampled"]),**shaping))
    with (HERE/"training-curves.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    from plotly.subplots import make_subplots
    import plotly.graph_objects as go
    fig=make_subplots(rows=2,cols=2,subplot_titles=("确定性开发面板两幕通过率","上一策略采样训练面板两幕通过率",
                                                     "Critic 的 MC 回报 RMSE","更新后整菜单 KL"))
    for arm,color in (("P","#275daa"),("G","#ac5726")):
        src=[r for r in rows if r["arm"]==arm]
        for i,key in enumerate(("dev_clear2","train_clear2","rmse","kl")):
            fig.add_trace(go.Scatter(x=[r["generation"] for r in src],y=[r[key] for r in src],name="RL-"+arm,
                legendgroup=arm,showlegend=i==0,line_color=color,mode="lines+markers"),row=1+i//2,col=1+i%2)
    fig.update_xaxes(dtick=1,title_text="更新代数")
    fig.update_yaxes(tickformat=".0%",row=1)
    fig.update_layout(template="plotly_white",height=680,title="OUTER-RL-0 自然跑局和学习曲线")
    fig.write_html(JOB/"analysis/training-curves.html",include_plotlyjs=True,full_html=True)
    return rows


def main():
    rows=curves()
    arms=("confirm-legacy","confirm-P","confirm-G","sample-init","sample-P","sample-G")
    pairs=[("confirm-legacy","confirm-P"),("confirm-legacy","confirm-G"),("confirm-P","confirm-G"),
           ("sample-init","sample-P"),("sample-init","sample-G"),("sample-P","sample-G")]
    if (JOB/"panels/extra-route/result.json").exists():
        arms+=("extra-legacy","extra-route")
        pairs.append(("extra-legacy","extra-route"))
    all_stats={}
    for arm in arms:
        panel_rows,stats=extract(arm)
        menus=sum(r["metrics"].get("projectable_card_menus",0) for r in panel_rows if r["resolved"])
        cells=defaultdict(Counter)
        for r in panel_rows:
            if r["resolved"]:
                receipt=read(JOB/"panels"/arm/f'{r["seed"]}.receipt.json')
                for kind,values in receipt["distribution"].items():
                    cells[kind].update(values)
        all_stats[arm]=stats|{"deck_diversity":diversity(panel_rows),"reward_components":reward_comparison(panel_rows),
            "policy_by_act_menu":{k:{"n":v["n"]}|{j:v[j]/v["n"] for j in v if j!="n"} for k,v in cells.items()},
            "projectable_card_menus":menus,"pick_per_projectable_menu":{k:n/max(1,menus) for k,n in stats["card_picks"].items()}}
    differences={b+"-vs-"+a:compare(a,b) for a,b in pairs}
    write(HERE/"capability.json",all_stats)
    write(HERE/"paired.json",differences)
    write(HERE/"learning.json",rows)
    write(HERE/"production-divergence.json",{str(g):production_divergence(g)
        for g in range(2,read(JOB/"selected.json")["generation"]+1)})
    write(HERE/"training-behavior.json",{f"{a}{g}":extract("train-1" if g==1 else f"train-{a}{g}")[1]
        for g in range(1,read(JOB/"selected.json")["generation"]+1) for a in ("P","G")})
    import runpy
    runpy.run_path(str(HERE/"tables.py"),run_name="__main__")


if __name__=="__main__":
    main()
