"""Human-readable companion to the machine-readable paired and behavior tables."""
from collections import Counter
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
NAMES={"confirm-legacy":"Legacy","confirm-P":"RL-P","confirm-G":"RL-G","sample-init":"采样 Init",
       "sample-P":"采样 P","sample-G":"采样 G","extra-legacy":"附加 Legacy","extra-route":"附加路线读出"}


def pct(x):
    return "—" if x is None else f"{100*x:.2f}%"


def effect(item,scale=100):
    mean=item["diff"]*scale
    low,high=[x*scale for x in item["ci"]]
    return f"{mean:+.2f} [{low:+.2f}, {high:+.2f}]"


def top(values,n):
    return "、".join(f"{k} × {v}" for k,v in Counter(values).most_common(n))


def main():
    data=json.loads((HERE/"capability.json").read_bytes())
    diff=json.loads((HERE/"paired.json").read_bytes())
    text=["# 两幕独立确认与行为分布","",
          "主确认、采样确认和附加试验各自使用独立的共同自然开局。胜率按已结算世界计算。配对能力差用同一初始种子作单位重采样 5,000 次。表中区间为 95%。",
          "","## 实际结局","",
          "| 面板 | 已结算／已分配 | 第一幕通过 | 一幕 Boss 抵达后击破 | 第二幕 Boss 抵达 | 二幕 Boss 抵达后击破 | 两幕击杀数 | 两幕通过率及 Wilson 区间 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    panels=[(NAMES[k],data[k]) for k in NAMES if k in data]
    for name,s in panels:
        m=s["means"]
        lo,hi=s["wilson95"]
        text.append(f'| {name} | {s["resolved"]}/{s["assigned"]} | {pct(m["clear1"])} | {pct(s["conversion"]["1"])} | {pct(m["reach2"])} | {pct(s["conversion"]["2"])} | {s["wins"]} | {pct(m["clear2"])} [{pct(lo)}, {pct(hi)}] |')
    text+=["","### 配对差，单位为百分点","",
           "| 后者减前者 | 两幕通过 | 第一幕通过 | 第二幕 Boss 抵达 | 第二幕抵达后击破 | 新增击杀／丢失击杀 | 双侧精确 McNemar p | 未决导致的全样本差值范围 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for pair,v in diff.items():
        after,before=pair.split("-vs-")
        d=v["differences"]
        text.append(f'| {NAMES[after]} − {NAMES[before]} | {effect(d["clear2"])} | {effect(d["clear1"])} | {effect(d["reach2"])} | {effect(d["boss2"])} | {v["discord"].get("01",0)} / {v["discord"].get("10",0)} | {v["exact_mcnemar_two_sided"]:.3f} | [{100*v["worst_case_primary"][0]:+.2f}, {100*v["worst_case_primary"][1]:+.2f}] |')
    text+=["","预设的区间来自共同开局配对 bootstrap。另列双侧精确 McNemar 检验作为少量胜负分歧时的事后敏感性分析。它在胜负分歧数给定时，检验新增和丢失击杀是否等可能。"]
    text+=["","## 探索是否改变选择","",
           "三种采样策略在相同起点独立运行，表内只计入实际由 Actor 采样的多候选菜单。每格依次为决策数、正式动作平均概率、实际改选比例。分叉后各策略经过的状态可能不同。按训练代计算的整菜单 KL 和首选变化另见检查点记录。",
           "","| 幕／菜单 | 初始采样 | RL-P 采样 | RL-G 采样 |",
           "|---|---:|---:|---:|"]
    for act in (1,2):
        for kind,label in (("route","路线"),("card","选牌"),("rest","营火"),("smith","具体升级")):
            row=[f"第 {act} 幕／{label}"]
            for arm in ("sample-init","sample-P","sample-G"):
                cell=data[arm]["policy_by_act_menu"].get(f"act{act}/{kind}")
                row.append(f'{cell["n"]} ／ {pct(cell["official_mass"])} ／ {pct(cell["actual_differs"])}' if cell else "—")
            text.append("| "+" | ".join(row)+" |")
    text+=["","## 构筑、资源与访问","",
           "每个资源单元为终止时均值及四分位范围，涵盖死亡与成功。筑组距离使用除初始牌以外卡名多重集的 Jaccard 距离，各面板固定抽取 2,048 对不同来源。",
           "","| 面板 | 永久升级牌 | 遗物 | 牌组规模 | 金币 | 终局 HP | 剩余药水 | 唯一牌组 | 平均牌组距离 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name,s in panels:
        parts=[name]
        for k in ("upgrades","relics","deck","gold","terminal_hp","potions_left"):
            q=s["quartiles"][k]
            parts.append(f'{s["means"][k]:.2f} [{q[0]:.0f}, {q[2]:.0f}]')
        parts+=[str(s["unique_decks"]),f'{s["deck_diversity"]["mean_multiset_jaccard_distance"]:.3f}']
        text.append("| "+" | ".join(parts)+" |")
    text+=["","下表按每个自然开局求均值。各幕房型按普通、精英、营火、事件排列。战斗按实际结算记数，营火与事件按移动后出现的原生相位记数。",
           "","| 面板 | 第一幕四类房 | 第二幕四类房 | 休息／选择升级 | HP <35% 的休息／升级次数合计 | 喝药／局 | 卡奖跳过率 |",
           "|---|---|---|---:|---:|---:|---:|"]
    for name,s in panels:
        m=s["means"]
        rooms=[" / ".join(f'{m.get(f"a{act}_{k}",0):.2f}' for k in ("ordinary","elite","camp","event")) for act in (1,2)]
        low=s["low_hp_choices"]
        text.append(f'| {name} | {rooms[0]} | {rooms[1]} | {m.get("rest",0):.2f} / {m.get("smith",0):.2f} | {low.get("rest_low_hp",0)} / {low.get("smith_low_hp",0)} | {m.get("potions",0):.2f} | {pct(s["skip_rate"])} |')
    text+=["","## 普通战斗与奖励","",
           "| 面板 | 普通战斗数 | 平均净扣 HP | 平均归一化净战损 | 超过 15% | 普通战斗死亡率 | U／N／D 曾触顶比例 |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for name,s in panels:
        normal=s["ordinary"]
        cap=" / ".join(pct(s["cap"][k]["ever"]) for k in ("U","N","D"))
        text.append(f'| {name} | {normal["n"]} | {normal["loss_hp"]:.2f} | {pct(normal["loss_fraction"])} | {pct(normal["high"])} | {pct(normal["death"])} | {cap} |')
    text+=["","净战损按合同将治疗带来的负战损截为零。战损比较同时受访问房型、具体遭遇、入场血量及存活到该层的人群影响。共同支持范围的重加权以对照臂的幕、遭遇和入战 HP 比例四档为权重。",
           "","| 后者减前者 | 原始归一化净战损差及区间，百分点 | 重加权差，百分点 | 对照／候选共同支持覆盖 |",
           "|---|---:|---:|---:|"]
    for pair,v in diff.items():
        after,before=pair.split("-vs-")
        m=v["ordinary_reweighted"]
        text.append(f'| {NAMES[after]} − {NAMES[before]} | {effect(v["differences"]["ordinary_fraction"])} | {100*m["diff"]:+.3f} | {pct(m["left_coverage"])} / {pct(m["right_coverage"])} |')
    text+=["","## 死亡、选牌与首处分歧","",
           "每项列出本面板最常见的三种死亡遭遇与楼层。各卡牌全部暴露次数、每次暴露后的选择率、各楼层和全部遭遇计数见同目录 capability.json。",
           "","| 面板 | 死亡遭遇 | 死亡楼层 | 最常拿取的卡及暴露后选择率 |",
           "|---|---|---|---|"]
    for name,s in panels:
        picks="、".join(f'{k} × {v} ({pct(s["pick_given_exposure"].get(k))})' for k,v in Counter(s["card_picks"]).most_common(3))
        text.append(f'| {name} | {top(s["death_encounters"],3)} | {top(s["death_floors"],3)} | {picks} |')
    text+=["","### 共同种子的动作序列","",
           "| 配对 | 共同已结算 | 局外序列相同 | 首次在相同菜单改选 | 首差上下文未匹配 |",
           "|---|---:|---:|---:|---:|"]
    for pair,v in diff.items():
        after,before=pair.split("-vs-")
        counts=v["outside_action_pairs"]
        text.append(f'| {NAMES[after]} − {NAMES[before]} | {v["pairs"]} | {counts.get("identical",0)} | {counts.get("different_action",0)} | {counts.get("unmatched_first_decision",0)} |')
    text+=["","下表选每组配对按种子顺序遇到的首个实际分歧。完整牌组、遗物和其他分歧例在 paired.json 中。",
           "","| 配对 | 种子 | 幕／楼层／原生步 | 菜单 | 对照动作 → 候选动作 | 结局 |",
           "|---|---:|---|---|---|---|"]
    for pair,v in diff.items():
        after,before=pair.split("-vs-")
        w=v["first_divergences"]
        if not w:
            text.append(f'| {NAMES[after]} − {NAMES[before]} | — | — | — | 无记录分歧 | — |')
            continue
        witness=w[0]
        o,n=witness["old"],witness["new"]
        text.append(f'| {NAMES[after]} − {NAMES[before]} | {witness["seed"]} | {o[1]}/{o[2]}/{o[0]} | {o[3]} | {o[8]} → {n[8]} | {" / ".join(witness["outcomes"])} |')
    (HERE/"behavior.md").write_text("\n".join(text)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
