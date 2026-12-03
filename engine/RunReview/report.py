"""Write the diagnostic report from paired outcomes, separate from the chronological run review."""
from collect import *
from reading import name

LABEL={"latest8213":"Latest 8213","9c1-best":"REP-9C.1 Best","selected-full-best":"REP-10A 开发 Best U1600",
       "10a-latest":"REP-10A U5313","u4096":"REP-10A U4096","u5313":"REP-10A U5313"}
def link(text,file):return f"[{text}](../experiments/m1-rep-10a1/{file})"
def table(head,rows):
    return ["| "+" | ".join(head)+" |","|"+"|".join("---" for _ in head)+"|",
            *["| "+" | ".join(map(str,r))+" |" for r in rows],""]
def pct(n,d):return f"{n:,}（{n/d:.1%}）"

def main():
    history=read(OUT/"archived-act1.json");dev=read(OUT/"development-act1.json")
    same=read(OUT/"same-world-summary.json");fixed=read(OUT/"fixed-entry-summary.json")
    cases=read(OUT/"counterfactuals.json");branches=read(OUT/"action-sweep.json")
    routes=read(OUT/"route-choices.json");profiles=read(OUT/"boss1-build-profiles.json")
    q=dev["u5313"];sq=history["10a-latest"]["combined"];n=sq["n"]
    md=["# REP-10A.1　首胜复盘与全流程瓶颈诊断","",
        f"在已封存的 {n:,} 个自然世界中，U5313 有 {sq['before']:,} 局未抵达 Boss1，另有 {sq['reached_failed']:,} 局抵达后未击破。第一幕合计淘汰 {sq['before']+sq['reached_failed']:,} 局（{(sq['before']+sq['reached_failed'])/n:.1%}）。首胜世界则揭示两种不同的困难：第 7 层同一精英入口四个模型贪心全败，但均能采样出胜局；第 46 层仅换到另一条自然路线留下的入口，四个模型的战斗采样合计由 128/128 胜降至 0/128。","",
        "U4096 供体首胜已按原生二进制、双方冻结权重、世界及 Actor 种子复现。623 个物理动作逐项相等，指纹 `518f672ec4cd394d`，依次击破 Boss1–4，最终 Victory、22 HP，干预账本为空。整场共 23 战、112 个玩家决策回合，另有局外事件、奖励和营地操作。原模型训练、奖励和局外策略保持冻结。[人类可读的完整首胜复盘](m1-rep-10a1-first-clear-review.md)","",
        "## 第一幕在哪里淘汰","",
        "主确认和追加复验共用的四个历史模型包含 U1600。U4096 仅参加本轮首胜研究。下表从逐局 Boss 到达、击破与状态字段重算，三类互斥，百分比均以 13,312 为分母。",""]
    md+=table(["归档模型","未抵达 Boss1","抵达但未击破","击破 Boss1","到场者击破率"],[
        [LABEL[k],pct(v["combined"]["before"],n),pct(v["combined"]["reached_failed"],n),pct(v["combined"]["passed"],n),
        f"{v['combined']['passed']/(n-v['combined']['before']):.1%}"] for k,v in history.items()])
    md.extend(["U1600 和 U5313 的未抵达组各含 1 局 Truncated，其余第一幕淘汰均为 Death。历史整局摘要足以定位 Boss 边界，普通与精英、路线、卡牌和 HP 写入的细分来自额外的开发样本。"+link("按主确认及追加分母核对","archived-act1.json"),"",
        "### 独立开发样本的房间、资源和路线","",
        "提前划定连续的 128 个新世界（4110100000–4110100127），四个归档模型各从头贪心跑一遍，共 512 局。每局先由冻结执行文件裁决，再由只读观察器逐步复核物理序列及结算。以下保留全部已分配开局。",""])
    md+=table(["模型","普通战淘汰","精英淘汰","Boss1 淘汰","未决或其他","过 Boss1","休息 / 升级 / Restore"],[
        [LABEL[k],v["causes"].get("Ordinary",0),v["causes"].get("Elite",0),v["causes"].get("Boss",0),
         sum(c for j,c in v["causes"].items() if j not in ("Ordinary","Elite","Boss","Boss1 passed")),v["causes"].get("Boss1 passed",0),
         " / ".join(str(v["camp"].get(x,0)) for x in ("Rest","Smith","Restore"))] for k,v in dev.items()])
    md.extend(["U5313 的逐层战损如下。每行只在实际抵达该层的开局上计算，包含该层战斗。扣血来自原生玩家 HP 下降写入，治疗单列，范围为战斗内部及战斗结算；篝火和地图治疗另见资源账本。",""])
    md+=table(["全局层","抵达数","本层平均扣血","至本层累计扣血","至本层累计战斗治疗"],[
        [fl,v["reached"],f"{v['floor_loss']:.1f}",f"{v['cumulative_loss']:.1f}",f"{v['cumulative_heal']:.1f}"]
        for fl in (1,4,7,10,13,15,16) for v in [q["levels"][str(fl)]]])
    md.extend(["抵达 Boss1 的 U5313 开局按该战结局分组。升级牌张数、卡组大小、遗物和药水是可复核的构筑描述，单凭这些均值不能给一套牌定级。",""])
    md+=table(["Boss1 结果","局数","入场 HP","实战药水 / 局外携带","金币","牌数 / 已升级","遗物","此前休息 / 升级"],[
        [txt,v["n"],f"{v['hp']:.1f}",f"{v['potions']:.2f} / {v['carried_potions']:.2f}",f"{v['gold']:.1f}",
         f"{v['cards']:.1f} / {v['up']:.2f}",f"{v['relics']:.2f}",f"{v['rest']:.2f} / {v['smith']:.2f}"]
        for key,txt in (("all/won","击破"),("all/failed","淘汰")) for v in [q["boss"][key]]])
    md.extend(["从每个 Boss1 入口的上一物理动作单独恢复，读取第一项战斗决策之前的永久牌组。以下是 U5313 每套牌的平均张数。正格挡仅按原生卡面基础格挡大于零计，动态机制与遗物联动需要进战复验。"+link("四个模型按遭遇分组的构筑属性","boss1-build-profiles.json"),""])
    md+=table(["Boss1 结果","攻击牌","卡面正格挡","能力牌","基础 0 费","基础 2 费及以上","诅咒与状态"],[
        [label,*[f"{r[k]:.2f}" for k in ("attack","block_text","power","cost0","cost2plus","curse_status")]]
        for label,key in (("击破","all/won"),("淘汰","all/failed")) for r in [profiles["u5313"][key]]])
    md.extend(["同一 Boss 内也可检查差异。下表列出 U5313 的全部第一幕 Boss 遭遇，末列是胜组与败组各自的平均入场 HP。",""])
    md+=table(["遭遇","到达","死亡","战内平均累计扣血","胜 / 败入场 HP"],[
        [name(k,"encounters"),v["entered"],v["death"],f"{v['mean_loss']:.1f}",
        f"{q['boss'][k+'/won']['hp']:.1f} / {q['boss'][k+'/failed']['hp']:.1f}"] for k,v in q["encounters"].items() if k+"/won" in q["boss"]])
    md.extend(["精英遭遇中，U5313 在 Bygone Effigy 死亡 4/30，在 Phantasmal Gardeners 死亡 4/28，在 Skulking Colony 死亡 3/20。每条开发路线保存完整坐标、遭遇和行为。以第一次同时公开可走精英与其他房型为共同观察点，U5313 的分布如下。",""])
    md+=table(["首次可选精英的公开岔路","开局","Boss 前淘汰","Boss1 未击破","过 Boss1"],[
        [label,len(rs),sum(v["pre_boss"] for v in rs),sum(v["at_boss"] for v in rs),sum(v["passed"] for v in rs)]
        for key,label in (("chose-elite","选精英"),("chose-other","选其他房间"),("no-choice","未遇到这种岔路")) for rs in [routes["u5313"][key]]])
    initial_routes=zipped(LOG/"development-processed/u5313.json.gz")
    early_groups={label:[] for label in ("第 7 层及之前","第 8–10 层","第 11 层及之后","第一幕未进精英")}
    for run in initial_routes:
        first=next((e["floor"] for e in run["act1_fights"] if e["room"]=="Elite"),None)
        bucket="第一幕未进精英" if first is None else "第 7 层及之前" if first<=7 else "第 8–10 层" if first<=10 else "第 11 层及之后"
        early_groups[bucket].append(run)
    md.extend(["按路线实际进入第一场精英战的楼层分组，可以把地图强制经过的精英也计入。",""])
    md+=table(["首次遭遇精英","路线数","普通战淘汰","精英淘汰","Boss1 淘汰","过 Boss1"],[
        [label,len(gs),*[sum(r["act1_cause"]==k for r in gs) for k in ("Ordinary","Elite","Boss","Boss1 passed")]]
        for label,gs in early_groups.items()])
    md.extend(["主动选精英的 U5313 样本只有 1 局。路径可达性、此前受伤和商店选牌共同影响分组；也可能在见到岔路前就死亡。各路线的差异仅作描述。"+
               link("全部遭遇、卡牌出现率和逐层统计","development-act1.json")+" · "+link("配对世界的地图选择","route-choices.json")+" · "+link("U5313 逐局资源","development-worlds/u5313.jsonl"),"",
        "## 首胜世界中的配对完整开局","",
        "四个模型各运行 1 次贪心及 32 次温度 1.5 采样，共 132 局，所有模型复用同一组 Actor 随机种子。战外权重始终为 REP-5；在完整采样协议下，战外菜单也会采样。原首胜 Actor 种子单独复现，未并入这 32 次。",""])
    md+=table(["模型","贪心终点","采样通关","采样平均层","采样 Boss1 击破 / 到达","采样 Boss2 / 3 / 4 击破"],[
        [LABEL[k],str(int(v["greedy"]["floor"]))+" 层死亡",f"{v['sample']['wins']}/32",f"{v['sample']['floor']:.2f}",
         f"{v['sample']['boss_pass'][0]} / {v['sample']['boss1_reached']}"," / ".join(map(str,v["sample"]["boss_pass"][1:]))] for k,v in same.items()])
    md.extend(["132 局全部为 Death，未决 0。前两种贪心在第 39 层 Mecha Knight 精英死亡，U4096 在第 46 层永世沙漏死亡，U5313 在第 45 层试验体死亡。以下为采样中实际过 Boss1 的开局在第一幕结算后的资源。",""])
    md+=table(["模型","过幕数","平均 HP","金币","牌数 / 升级牌","遗物","携带药水"],[
        [LABEL[k],v["sample"]["boss_pass"][0],f"{s['hp']:.1f}",f"{s['gold']:.1f}",f"{s['cards']:.1f} / {s['up']:.2f}",
         f"{s['relics']:.2f}",f"{s['potions']:.2f}"] for k,v in same.items() for s in [v["sample"]["act1_exit"]]])
    md.extend(["与首胜对齐，四条贪心轨迹都在第 1 层第 4 个物理动作首次分歧。当时世界、菜单和手牌相同。首胜用打击攻击小树枝史莱姆，Latest 8213 选防御，另三个模型用打击攻击中树枝史莱姆。32 个采样种子中，每个模型分别有 3 个首次分歧发生在开场事件、10 个发生在首次地图选择、19 个发生在第 1 层战斗。逐局文件记录原动作、替代动作，以及随后首个达到资源差异门限的共同楼层。"+
               link("全部 132 局和首次分歧","same-world-paired.jsonl")+" · "+link("六对模型按种子配对","cross-model-pairs.json"),"",
        "### 单动作替换后的整局后果","",
        "在原首胜的相同公开状态核验菜单指纹，只替换一次合法动作，随后继续原 U4096 温度 1.5 策略。此前物理前缀完全相同，Actor 随机流从开局连续消耗。原选择对照在每处都逐项复现 623 步。","",
        "- 第 1 层将打击改投中树枝史莱姆，首战结算从 43 HP 提高至 61 HP，该分支最终在第 31 层死亡。两张相同牌的物理槽位均保留。",
        "- 第 15 层首胜选择休息，Boss1 入场 107 HP；只改选锻造，后续照常由策略决策，Boss1 入场 80 HP，最终在第 28 层死亡。",
        "- 第 16 层首胜首出惊逃（StampedeCard），结算 67 HP。改出痛击后结算 55 HP、最终第 46 层死亡；改出啄击仍以 67 HP 结算并通关。","",
        "这些诊断分支各自延续游戏随机性与后续决策。局部多保住 HP 并未保证这个世界的最终胜利。所有替换，包括仍然通关的分支，均单列于研究复盘。"+link("五处整局替换的完整结果","single-action-full.json"),"",
        "## 相同真实入口的战斗复验","",
        "从世界初始状态重放首胜物理前缀，恢复 23 个真实战斗入口。四个模型在各入口的完整公开战场、合法菜单、敌人身份均与首胜一致。逐入口强制重放原战斗动作后，每步公开指纹、选中动作及最终 HP、耗药和胜负均吻合。每个模型在每个入口独立运行 1 次贪心和 32 次共同随机流采样，合计 3,036 场，原 HP、牌组和游戏随机状态随前缀恢复。"+link("逐入口复现证据","root-validation.json"),"",
        "以下每格依次为贪心结算 HP（死亡记 0）、采样胜场 / 32、采样全体平均结算 HP。药水与回合均逐次保存。",""])
    by={(r["floor"],r["model"]):r for r in fixed}
    def cell(r):return f"{r['greedy']['hp_all']:.0f}；{r['sample']['wins']}/32；{r['sample']['hp_all']:.1f}"
    md+=table(["首胜真实入口",*[LABEL[t] for t in MODELS]],[
        [f"{fl} 层 {name(by[fl,'u4096']['enc'],'encounters')}",*[cell(by[fl,t]) for t in MODELS]] for fl in (1,7,10,12,16,28,31,45,46)])
    md.extend(["四个 Boss 入口，U4096 贪心结算 HP 依次为 61、64、59、22。其 32 次采样平均耗药依次为 "+
          "、".join(f"{by[fl,'u4096']['sample']['potions']:.2f}" for fl in (16,31,45,46))+" 瓶，平均末回合为 "+
          "、".join(f"{by[fl,'u4096']['sample']['rounds']:.1f}" for fl in (16,31,45,46))+"。第 7 层 U4096 的 17 个采样败局均为玩家 HP 耗尽，死亡时场上仍有 Wriggler。"+
          "全部 89 个固定入口败局均另外复放至将玩家 HP 写为 0 的动作。34 场写入带具体意图来源，55 场来源栈为空，逐例保留同一步伤害事件和公开敌方意图。"+
          link("23 个入口的分模型统计","fixed-entry-summary.json")+" · "+link("全部 3,036 次尝试","fixed-entry-trials.jsonl")+" · "+link("89 个败局的致死写入","fixed-entry-deaths.json")+" · "+link("完整物理历史","fight-entries.json"),"",
        "### 两种自然形成的最终 Boss 入口","",
        "U4096 供体与同世界 U4096 贪心路线都到达永世沙漏。供体入口为 83/120 HP、28 张牌、4 张升级牌、17 件遗物、22 金；贪心路线为 80/132 HP、32 张牌、3 张升级牌、16 件遗物、79 金。两边的实战药水栏均有 PotionShapedRock。供体保有 ArchaicTooth、FakeSneckoEye、Shuriken；另一条路线持有 ElectricShrymp、Gorget、ParryingShield。各自冻结入口交给四个模型，供体入口四个贪心全胜、采样 128/128 胜，另一入口四个贪心全败、采样 0/128 胜。构筑、物理历史及到场时的游戏随机状态均有差异，无法将差距归给某一张牌或 3 点 HP。","",
        "## 关键战斗的单动作反事实","",
        "选取供体的第一幕高损精英、Boss1、Boss4，同世界贪心失败的 Boss4，以及预留开发样本中 U5313 按种子顺序遇到的首个 Boss 死亡、精英死亡和同名仪式兽死亡。每处先比较实际选择、Actor 贪心及排名靠前的合法备选；再对每战至多前 24 个决策、每处至多 3 个物理动作测试。只替换首动作，随后由同一冻结模型贪心至整战终局。","",
        f"扩展检查保留全部 {sum(len(x['trials']) for x in branches)} 次替换。下表从每战优先选胜负反转、再选终局 HP 差最大的一个分歧，属于事后精选诊断。C 为下一次真实初始抽牌前回调；若先终局则报告终局。",""])
    for case_name in ("donor-7","development-elite"):
        b=next(x for x in branches if x["case"]==case_name)
        md.extend([f"**{name(b['enc'],'encounters')}，种子 {b['seed']}，第 {b['floor']} 层，本战第 {b['selected_depth']+1} 个决策。**",""])
        def fmt_boundary(x):
            q=x["boundary"]
            return "终局" if q is None or q["draw"]<0 else f"{q['board']['hp']} HP"
        def enemy_hp(x):
            q=x["boundary"]
            if not q or q["draw"]<0:return "终局"
            return " / ".join(str(e[1]) for e in q["board"]["enemies"])
        md+=table(["首动作","原轨迹选择","参考贪心","下一 C 玩家","下一 C 各敌方槽 HP","整战结局","结算 HP"],[
            [x["desc"],"是" if x["original"] else "","是" if x["greedy"] else "",fmt_boundary(x),enemy_hp(x),x["status"],x["hp"]] for x in b["selected"]])
    md.extend(["开发精英病例的 U5313 贪心死亡，同入口采样胜 13/32；其余三个冻结模型贪心均胜，采样分别胜 32、32、31 场。相反，在种子 4110100000 的 Vantom 和 4110100028 的仪式兽失败入口，四个模型各 32 次采样和贪心均失败。前者能观察到当前策略已能实现的制胜选择；后两处只支持这些固定条件下成功难以重现。"+
        link("共同状态、下一 C 和全战原生结果","counterfactuals.json")+" · "+link("全部局部替换及精选状态","action-sweep.json"),"",
        "## 证据与口径","",
        "首胜供体的原始完整开局、自然开发样本、固定历史战斗和单动作替换各有独立分母。固定世界反复改变 Actor 随机种子衡量该历史下的策略响应；它不能估计给定公开信息时所有合法隐藏世界的胜率。原 REP-10A 的两段正式独立面板仍为四个模型共 0/53,248 胜。本轮任何重放或替换后的 Victory 均不加入该数字。","",
        "首胜文档逐层列出每个奖励、商店、事件、篝火和地图决定。4 个整包跳过的卡牌奖励另从相同物理前缀领取并读取候选，在文档中标为分支观察。原生 HP 写入启用 REP-9D.0 的观察口径，每场首胜的未抵消扣血与治疗均已对回入场及结算 HP。","",
        link("预留世界、Actor 随机种子和冻结权重","contract.json")+" · "+link("首胜逐层账本","floors.json")+" · "+
        link("四个 Boss 和三个幕末构筑","builds.json")+" · "+link("原始外置分片及计算账本","archive.json")+
        " · [原 REP-10A 报告](m1-rep-10a-results.md)",""])
    (REPO/"docs/m1-rep-10a1-results.md").write_text("\n".join(md),encoding="utf8")

if __name__=="__main__":main()
