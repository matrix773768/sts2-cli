"""Render witness and regional tables from pinned analysis files."""
from argparse import ArgumentParser

from run import HERE, ROOT, read
from rank_inventory import read_gzip

REGION={"Overgrowth":"密林","Underdocks":"暗港","HIVE":"Hive"}
STAGE={"early":"早期","middle":"中期","late":"后期"}
CONDITIONS=("N","E","M")


def est(row,key="mean"):
    if key not in row:
        return "—"
    text=f"{row[key]:+.2f}"
    if row.get("ci") is not None:
        lo,hi=row["ci"]
        text+=f" [{lo:+.2f}, {hi:+.2f}]"
    return text


def render_witness(result):
    cases=read_gzip(result["cases"])
    out=["# 六个见证的满血复评明细","",
         "净战损越低越好。相对 B-XL 或另一候选的减损为正，表示前者保留更多 HP。区间为 95% 共同键配对重采样。M 为 2/3 N 加 1/3 E。死亡和用药按 N / E / M 顺序给出。"]
    for case in sorted(cases,key=lambda x:(x["menu"]["review_case"],x["menu"]["floor"])):
        menu=case["menu"]
        bxl=menu["bxl"]
        cards=[o["kind"] if o else "Skip" for o in menu["cards"]]
        out.extend(["",f'## {menu["review_case"]} F{menu["floor"]} · {REGION[case["source"]["region"]]}',"",
            f'原生菜单 {menu["id"]}，旧 B-XL 为 **{cards[bxl]}**。每房型 64 键，两折各 32 键。',"",
            "| 候选 | N 战损 | E 战损 | M 战损 | 相对 B-XL N | 相对 B-XL E | 相对 B-XL M | 死亡率 N / E / M | 用药 N / E / M |",
            "| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- |"])
        for i,name in enumerate(cards):
            opts=[case["estimates"][k]["options"][i] for k in CONDITIONS]
            loss=[f'{o["L"]["mean"]:.2f}' for o in opts]
            effects=[est(o["gain_vs_bxl"]) for o in opts]
            deaths=" / ".join(f'{o["death"]["mean"]:.2%}' for o in opts)
            potions=" / ".join(f'{o["potions"]["mean"]:.3f}' for o in opts)
            out.append("| "+" | ".join([name,*loss,*effects,deaths,potions])+" |")
        out.extend(["","| 条件 | 折 0 的排序 | 折 1 的排序 |","| --- | --- | --- |"])
        for cond in CONDITIONS:
            rows=[" → ".join(cards[i] for i in order) for order in case["ordering"][cond]]
            out.append(f"| {cond} | {' | '.join(rows)} |")
        out.extend(["","| 六组配对 A / B | N 选 A 的减损 | E 选 A 的减损 | M 选 A 的减损 |",
                    "| --- | --- | --- | --- |"])
        for grp in zip(*(case["estimates"][c]["pairs"] for c in CONDITIONS),strict=True):
            a,b=(grp[0][f] for f in ("a","b"))
            values=[est(r,"gain") for r in grp]
            out.append(f"| {cards[a]} / {cards[b]} | {' | '.join(values)} |")
        out.extend(["","| K | 两折首选一致率 | 跨折兑现对 B-XL |","| ---: | ---: | ---: |"])
        for k,r in case["reliability"].items():
            out.append(f'| {k} | {r["same_choice"]:.1%} | {r["held_mean"]:+.2f} |')
    return "\n".join(out)+"\n"


def render_region(data):
    text=["# 地区、阶段与攻防分层","",
          "训练用于描述。独立确认使用原封点。区间按自然祖先聚类重采样。每格括号内为参与该比较的菜单数与祖先数。D 为防御，A 为攻击，S 为跳过。"]
    for panel in ("train","confirm"):
        text.extend(["",f"## {'训练描述' if panel=='train' else '独立确认'}","",
                "| 分层 | 菜单 / 祖先 | 防御 / 攻击机会菜单 | 条件 | D 对 A | D 对 S | A 对 S |",
                "| --- | ---: | ---: | --- | --- | --- | --- |"])
        for name,g in data[panel]["groups"].items():
            name="/".join(REGION.get(x,STAGE.get(x,x)) for x in name.split("/"))
            for kind,values in g["outcomes"].items():
                columns=[]
                for x in ("defense-vs-attack","defense-vs-skip","attack-vs-skip"):
                    b=values["comparisons"][x]
                    columns.append(f'{est(b)}（{b["menus"]}/{b["ancestors"]}）')
                text.append(f'| {name} | {g["menus"]}/{g["ancestors"]} | {g["defense_opportunities"]}/{g["attack_opportunities"]} | {kind} | {" | ".join(columns)} |')
    return "\n".join(text)+"\n"


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument("reliability")
    args.add_argument("regional")
    cfg=args.parse_args()
    (HERE/"witness-tables.md").write_text(render_witness(read(ROOT/cfg.reliability/"result.json")),encoding="utf8")
    (HERE/"regional-tables.md").write_text(render_region(read(ROOT/cfg.regional/"result.json")),encoding="utf8")


if __name__=="__main__":
    main()
