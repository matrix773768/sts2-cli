"""Render compact human-readable tables from the verified experiment summaries."""
from stats import *
def render():
    panels=read(HERE/"factorial.json");cf=read(HERE/"counterfactual.json");bank=read(HERE/"roots.json")["actions"]
    out=["# REP-4C 指标明细",""]
    def grid(columns,data):
        out.extend(["| "+" | ".join(columns)+" |","|"+"|".join(["---"]*len(columns))+"|"])
        out.extend("| "+" | ".join(map(str,row))+" |" for row in data);out.append("")
    def ci(v):return f"{v[0]:+.4f} [{v[1]:+.4f}, {v[2]:+.4f}]"
    for g,tag in (("greedy","贪心"),("stochastic","随机")):
        p=panels[g];out.extend([f"## {tag}新开局",""])
        grid(["臂","胜","负","未决","幕1/2/3到达","Boss 1 遭遇/通过","Boss 2","Boss 3","Boss 4","楼层","累计奖励"],
            [[a,*[int(v[k]) for k in ("win","death","unresolved")],
               "/".join(str(int(v[f"reach{i}"])) for i in (1,2,3)),
               *[f"{int(v[f'seen{i}'])}/{int(v[f'pass{i}'])}" for i in range(1,5)],
               f"{p['means'][a]['floor']:.3f}",f"{p['means'][a]['reward']:.5f}"] for a,v in sorted(p["totals"].items())])
        out.extend(["资源为每个新开局的均值。战斗净损包含结算治疗，动作间掉血按可见 HP 下降累计。",""])
        grid(["臂","战斗净损","动作间战斗掉血","战斗回血","精英","增牌","减牌","升级层数","金币流入","金币流出","药水入","药水出","实际使用"],
            [[a,*[f"{v[k]:.2f}" for k in ("net_fight_hp_loss","hp_down_in_combat","hp_up_in_combat","elites","cards_added","cards_removed","upgrades","gold_in","gold_out","potion_in","potion_out","potion_used")]] for a,v in sorted(p["means"].items())])
    out.extend(["## 每个候选首动作的完整跑局结果","","每格是先求各根有效终局均值，再对该类根等权平均。F 为 FF 随机续策，CC 为单独纠正弃金的 B 随机续策。首动作顺序与报告一致。Boss 各栏是从新开局累计的通过比例。完整终局均为死亡。有效配对差和区间另按共用随机重复计算。",""])
    cats={"gold":"金币","rest":"篝火","card":"选牌","blood":"鲜血药水","shop":"商店"}
    data=[]
    for cat,label in cats.items():
        rs=[r for r in cf["roots"] if r["category"]==cat]
        for arm in ("BB","FF","CC"):
            for act in (0,1):
                z=[r["candidates"][arm][act] for r in rs]
                data.append([label,arm,act+1,sum(p["n"] for p in z),*[f"{mean(p[k] for p in z):.5f}" for k in ("total","q","floor","pass1","pass2","pass3","pass4","win")]])
    grid(["类别","续策","首动作","有效终局数","含前缀奖励","根起剩余奖励","终局楼层","Boss 1","Boss 2","Boss 3","Boss 4","胜率"],data)
    out.extend(["## Critic 自举与训练目标","","数值是候选一减候选二的奖励差。B2 随机续策，区间按世界聚类。物理步按实际引擎决策计，训练步按根所属的 GAE 时间尺度计。",""])
    grid(["类别","物理一步","物理五步","训练一步","训练五步","训练 λ 目标","终局 MC"],
        [[name,*[ci(cf["summary"][cat]["summary"]["BB_"+k]) for k in ("one","five","interval1","interval5","gae","q")]] for cat,name in cats.items()])
    out.extend(["## 篝火按缺失 HP 分层","","首动作进入锻造相对休息的剩余回报差，真实升级选择由续策完成。每组 8 个根，区间按种子聚类。",""])
    group=lambda r:0 if r["hp"]==r["max_hp"] else 1 if r["max_hp"]-r["hp"]<=5 else 2
    grid(["缺失 HP","B2 续策","FF 续策","FF 与 B2 动作差之差"],[
        [name,*[ci(v) for v in intervals([[r["differences"]["BB"]["q"][0],r["differences"]["FF"]["q"][0],r["interaction"]["q"][0]] for r in rs],worlds=[r["seed"] for r in rs])]]
        for k,name in enumerate(("0","1–5","6 及以上")) for rs in [[r for r in cf["roots"] if r["category"]=="rest" and group(bank[r["id"]])==k]]])
    (HERE/"tables.md").write_text("\n".join(out),encoding="utf8")
if __name__=="__main__":render()
