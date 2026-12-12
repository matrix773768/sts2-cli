"""Rebuild the human-readable tables from the small committed summaries alone."""
from pathlib import Path
import gzip
import orjson

HERE=Path(__file__).resolve().parent


def load(name):
    return orjson.loads((HERE/(name+".json")).read_bytes())


def pct(x):
    return f"{100*x:.2f}%" if x is not None else "—"


def ci(v,scale=100):
    return f"[{v[0]*scale:+.2f}, {v[1]*scale:+.2f}]"


def vector(v):
    return " / ".join(f"{x:.3f}" for x in v)


def main():
    data=orjson.loads(gzip.decompress((HERE/"capability.json.gz").read_bytes()))
    doc=["# OUTER-RL-2 / PROFILE-0 统计附表","",
         "每个自然面板按分配开局列出分母，率以实际结算为分母。区间是 Wilson 95% 区间。所有配对差按相同原始开局计算。",""]
    def table(title,header,rows):
        doc.extend(["## "+title,"","| "+header+" |","|"+"---|"*(header.count("|")+1)])
        doc.extend("| "+" | ".join(map(str,row))+" |" for row in rows)
        doc.append("")
    hist=load("history")
    groups=["P","A/B","C","D"]
    table("历史原生首批回报","列 | 均值 | 方差 | 5% | 25% | 中位 | 75% | 95% | 与 P 相关 | 进度逆序率 | 第一幕 | 第二幕",
        [[a,*[f"{x[i]:.3f}" for x in (hist["overall"]["score"]["mean"],hist["overall"]["score"]["variance"],
          *hist["overall"]["score"]["q"][1:-1],hist["correlation"][0])],pct(hist["inversion"][i]),
          *[f'{hist["overall"][j]["mean"][i]:.3f}' for j in ("first","second")]] for i,a in enumerate(groups)])
    table("历史分阶段回报","阶段 | 局数 | 均值 P / AB / C / D | 中位 | 高于胜局比例 C / D",
        [[k,v["n"],vector(v["score"]["mean"]),vector(v["score"]["q"][3]),
          " / ".join(map(pct,hist["beat_win"][k][2:])) if k!="win" else "—"] for k,v in hist["stages"].items()])
    fits=load("checkpoints")
    rows=[]
    for k,r in fits.items():
        s=data[r["block"]]
        ev=r["baseline"]["explained_variance"]
        p=s["policies"]["all"]["mean"]
        cc=r["epochs"][-1]
        dev=data["dev-"+k]
        rows.append([k,s["resolved"],r["decisions"],r["updates"],s["wins"],pct(p[0]),pct(p[1]),f"{p[2]:.3f}",
             f"{ev:.3f}",f'{cc["explained_variance"]:.3f}',f'{cc["kl"]:.5f}',pct(cc["clip_fraction"]),
             pct(dev["policies"]["all"]["mean"][4]),dev["wins"]])
    table("三代 MC PPO","权重 | 实结 | 决策 | 更新 | 训练双幕胜 | 改选 | 正式动作概率 | 熵 | 更新前 EV | 训练后 EV | KL | 截断率 | 开发翻转 | 开发胜",rows)
    doc.append("更新前 EV 来自本代尚未用于更新的新轨迹。开发集每组 128 局。A/B 首批各自采集，B/C/D 首批共用。熵与 KL 用自然对数。\n")
    labels=["det-legacy","det-camp",*["det-"+a for a in "ABCD"],*["sample-"+k for k in ("A0","B0","A","B","C","D")]]
    def ability(title,panel):
        table(title,"策略 | 实结 / 分配 | 一幕过 | 抵达二幕 Boss | 抵达击破 | 两幕胜 | 两幕率 | Wilson 95%",
            [[k,f'{d["resolved"]}/{d["assigned"]}',pct(d["means"]["clear1"]),pct(d["means"]["reach2"]),
              pct(d["conversion"]["2"]),d["wins"],pct(d["means"]["clear2"])," – ".join(map(pct,d["wilson95"]))] for k,d in panel.items()])
    ability("主确认",{k:data[k] for k in labels})
    ability("画像部署",{k:data[k] for k in ["live-legacy","live-public","live-augmented"]})
    ability("追加复验，独立于主确认",load("replication-summary"))
    extra=load("camp-extra-results")
    ability("追加营火复验",{k:extra[k] for k in ["legacy","camp"]})
    def pairs(title,panel):
        rows=[]
        for k,d in panel.items():
            if "~" not in k:
                continue
            r=d["differences"]["clear2"]
            rows.append([k,d["pairs"],d["discord"].get("01",0),d["discord"].get("10",0),
                       f'{100*r["diff"]:+.2f}',ci(r["ci"]),ci(d["worst_case_primary"]),
                       f'{d["exact_mcnemar_two_sided"]:.4g}',f'{d["holm"]:.4g}' if "holm" in d else "—"])
        table(title,"左减右 | 配对 | 增胜 | 丢胜 | 百分点 | 95% 区间 | 未决界 | 精确 p | Holm p",rows)
    pairs("主确认配对",load("audit-paired"))
    pairs("画像部署配对",load("deploy-live-result"))
    pairs("追加配对",dict(load("replication-paired"),**{"camp~legacy":extra["comparison"]}))
    table("主确认分幕分菜单探索","采样 | 幕与菜单 | 次数 | 改选 | 正式动作概率 | 熵 | KL 至初始先验 | 首选翻转 | 去先验改选 | 正式残差名次",
        [[name,k,v["n"],pct(p[0]),pct(p[1]),f"{p[2]:.3f}",f"{p[3]:.4f}",pct(p[4]),pct(p[5]),f"{p[7]:.3f}"]
          for name in labels[6:] for k,v in sorted(data[name]["policies"].items()) for p in [v["mean"]]])
    rows=[]
    for arm in "ABCD":
        d=data["sample-"+arm]["advantage"]["AB" if arm in "AB" else arm]
        rows.append([arm,f'{d["ev"]:.3f}',*["%.3f"%x for x in d["corr"][:7]]])
    table("确认集 Critic 与未来分量对优势的相关性","臂 | EV | 进度 | 弱 U | 弱 N | 弱扣分 | 强 U | 强 N | 强扣分",rows)
    doc.append("分量按每次决策尚未发生的净变化计算，扣分带负号。只有实际使用的分量进入各臂优势，其余列用于比较。\n")
    rep=load("replication-summary")
    focus=load("replication-focus")["arms"]
    table("追加复验普通战","臂 | 总战数 | 场 / 局 | HP 损失 | 损失比例 | >15% | >30% | >50% | 死亡 / 战 | 前八层死 / 局",
        [[k,s["ordinary"]["n"],f'{d["means"][4]:.3f}',f'{s["ordinary"]["loss_hp"]:.3f}',pct(s["ordinary"]["loss_fraction"]),
          *map(pct,d["loss"]),pct(s["ordinary"]["death"]),pct(d["means"][9])] for k,d in focus.items() for s in [rep[k]]])
    table("追加复验资源变化","臂 | 精英 / 局 | 休息 | 升级营火 | 低血回血次数 / 机会 | 药水使用 | 净升级 | 净遗物 | P / AB / C / D",
         [[k,*[f"{v:.3f}" for v in [d["means"][5],s["rest"],s["smith"]]],
           f'{round(low["mean"]*low["n"])}/{low["n"]}',*[f"{d['means'][i]:.3f}" for i in (6,10,11)],vector(d["means"][:4])]
           for k,d in focus.items() for s in [rep[k]["means"]] for low in [d["rest"]["low"]]])
    table("追加复验 Boss 入口","臂 | 幕 | 次数 | HP | 血量比 | 最大 HP | 牌数 | 升级 | 遗物 | 药水 | 击破率",
          [[k,a,d["n"],f"{v[0]:.2f}",pct(v[1]),*[f"{x:.2f}" for x in v[2:7]],pct(v[7])]
           for k,r in focus.items() for a,d in r["entrance"].items() for v in [d["mean"]]])
    kinds=["class/Attack","defense","class/Power","draw","energy","cost/-1","cost/0","cost/1","cost/2","cost/3",
           "pair/draw+energy","pair/exhaust+exhaust_payoff","pair/lose_hp+hp_payoff","pair/strength+attack"]
    def rate(r):
        return f"{r[1]}/{r[0]} ({pct(r[2])})" if r else "—"
    table("追加复验卡牌暴露条件拿取率","类别 | A | B | C | D",
          [[k,*[rate(focus[a]["categories"].get(k)) for a in "ABCD"]] for k in kinds])
    doc.append("按有可投影该类牌的菜单计，类别可以重叠。费用 3 含更高费用。pair 表示已有一端且暴露另一端，机制识别不代表战斗实际触发。\n")
    table("追加复验逐死亡楼层的平均回报","楼层 | B 局数 | B 的弱回报 | C 局数 | C 的强战损回报 | D 局数 | D 的强成长回报",
          [[fl,*[v for i,a in enumerate("BCD",1) for r in [focus[a]["by_floor"].get(str(fl))]
               for v in ([r["n"],f'{r["mean"][i]:.3f}'] if r else [0,"—"])]]
           for fl in sorted({int(k) for a in "BCD" for k in focus[a]["by_floor"]})])
    profile=load("profile-metrics")
    rows=[]
    for split in ("train","dev","confirm"):
        for k,d in profile[split]["metrics"].items():
            rows.append([split,k,*[f'{d[t]["mean"]:.3f}' for t in ("absolute","difference")],
                         *[pct(d[t]["mean"]) for t in ("pair","within","excess","top1","top3","gap_0","gap_5","gap_15")]])
    table("逐敌人预测","集合 | 方法 | 单点 MAE | 差值 MAE | 排序 | 同房型 | 相对弱点 | Top1 | Top3 | ≤5 | 5–15 | >15 HP",rows)
    table("针对性选牌收益，正值为少损 HP","比较 | 目标 | 其余 | 平均 | 最难 | Boss",
      [[k,*[f'{x:+.2f} {ci([lo,hi],1)}' for x,lo,hi in zip(r["mean"],*r["ci95"])]]
       for k,r in profile["growth"]["improvement"].items()])
    doc.append("未标注减项的选牌器均相对 B-XL。label 以一折实测选牌、另一折兑现，再交换折。所有区间按祖先重采样。\n")
    (HERE/"evidence.md").write_text("\n".join(doc),encoding="utf8")


if __name__=="__main__":
    main()
