"""Produce the twelve Markdown review dossiers from frozen machine evidence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re

from review_battle_pages import blind_page, combat_page, search_page
from review_build_pages import build_page, end_positions
from review_index import read_gzip
from review_job import ARM, BASE, HERE, POLICY, REPO, ROOT, open_pin, pin, read, sha
from review_present import CARDS, ENEMY_SOURCE, Names, md_table, path_link

def write(path, text):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix==".md":
        text="\n".join(line.rstrip() for line in text.splitlines())
    path.write_text(text.rstrip()+"\n",encoding="utf8",newline="\n")


def json_write(path,data):
    write(path,json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))


def case_counts(doc):
    rows=doc["run"]["rows"]
    indices=[r["step"] for r in rows if any(a.startswith("PickCardReward") for a in r["menu"])]
    faces={r["step"]:r["faces"] for r in doc["observed"].get("reward_faces",[])}
    for row in rows:
        if row["step"] not in indices:
            continue
        found=faces[row["step"]]
        offers=row["offers"]
        for p, cards in enumerate(found):
            if offers["bundles"] is None:
                (c,), (kind, upgraded)=cards,offers["cards"][p]
                assert (c["kind"],c["level"]>0)==(kind,upgraded)
            else:
                assert [c["kind"] for c in cards]==offers["bundles"][p]
        assert len(found)==len(offers["cards"])
    assert len(faces)==len(indices)
    case=doc["case"]
    terminal=[q for q in doc["search"] if case["entry_step"]<=q["step"]<=case["end_step"]]
    return dict(outside=len(rows),rewards=len(indices),reward_faces=len(faces),bxl=len(doc["bxl"]),
                outside_logits=len(doc["outside_scores"]),combat=len(doc["observed"]["actions"]),actor=len(doc["actor"]),
                C=len(doc["run"]["settled"][-1]["cs"]),search_roots=len(terminal), roots_without_complete_C=sum(q["count"]==0 for q in terminal),
                roots_without_scoring=sum(bool(q["count"]) and q.get("scores") is None for q in terminal),
                complete_options=sum(q["count"] for q in terminal),b_quotes=len(doc["b_quotes"]),c_quotes=len(doc["c_quotes"]))


def glossary(names, available, root):
    refs=[]
    lines=["# 卡牌机制索引", "", "卡名保留原生 ID。中文名称只作为仓库现有语言表的检索别名。本资料以 v0.113.0 实际卡面和原生效果函数为准。英文机制简注摘自固定源码注释，遇到版本分支时以链接中的 v0.113.0 实现为准。每种升级及附魔实例见具体奖励行与原生板面。", "" ]
    for k, cards in sorted(available.items()):
        lines.extend([f'<a id="card-{k.lower()}"></a>',f"## {names.name('cards',k,with_id=True)}","" ])
        effect=names.effect(k)
        sample=sorted({names.card(c,True,True) for c in cards})
        lines.extend([f"**见过的实际奖励卡面** · {' / '.join(sample)}。", ""])
        if effect:
            path,number,brief=effect
            lines.extend([brief or "按原生效果函数及卡面字段核对。","",
                          f"[v0.113.0 原生实现]({path_link(path,root)}#L{number})",""])
            refs.append(pin(path))
        else:
            lines.extend(["原生效果分派需要从注册表解析。", "",
                          f"[原生注册表]({path_link(CARDS/'dispatch.rs',root)})", ""])
    refs.append(pin(CARDS/"dispatch.rs"))
    return "\n".join(lines),refs


def standalone(parts):
    def prefix(text,kind):
        text=text.replace('id="s',f'id="{kind}-s').replace('](#s',f'](#{kind}-s')
        text=text.replace('../cards.md','cards.md').replace('../README.md','README.md')
        return re.sub(r"\]\((0[0-3]-[a-z]+\.md|evidence\.json)",r"](case-01/\1",text)
    intro="# 首例完整复盘 · case-01\n\n先读决策题可保留独立判断。以下各节按构筑、战斗和搜索证据组织。\n"
    return "\n\n---\n\n".join([intro,*(prefix(text,key) for key,text in parts.items())])


def render(capture, displays, root):
    result=ROOT/capture/"result.json"
    report=read(result)
    display_result=read(ROOT/displays/"result.json")
    assert display_result["capture"]==pin(result)
    paths=read_gzip(display_result["paths"])
    selection=read(open_pin(report["selection"]))
    assert selection["policy"]==sha(POLICY) and selection["base"]==BASE
    names=Names()
    available={}
    docs=[]
    roster=[]
    summaries=[]
    for record in report["cases"]:
        label=record["case"]
        data=read_gzip(record["raw"])
        case=data["case"]
        assert case["case"]==label and case["arm"]==ARM and case["verification"]=="FULL"
        assert data["receipt"]["review_detail"]
        count=case_counts(data)
        assert count["outside"]==count["outside_logits"] and count["combat"]==count["actor"]
        resolved={(r["step"],r["candidate"]):r["actions"] for r in paths[label]}
        assert len(resolved)==record["candidate_verified"]
        for reward in data["observed"]["reward_faces"]:
            for group in reward["faces"]:
                for card in group:
                    available.setdefault(card["kind"],[]).append(card)
        folder=root/label
        pages={"blind":blind_page(names,data),"build":build_page(names,data),"combat":combat_page(names,data),
               "search":search_page(names,data,resolved)}
        assert "实际选择" not in pages["blind"] and "真实结算" not in pages["blind"] and "logit" not in pages["blind"]
        for key,filename in (("blind","00-decisions.md"),("build","01-build.md"),("combat","02-combat.md"),("search","03-search.md")):
            write(folder/filename,pages[key])
        label_hash=sha256((folder/"00-decisions.md").read_text("utf8").encode()).hexdigest()
        evidence=dict(schema="rep22-act2-human-review-v1",case=case,original=dict(asset=case["source"],arm=ARM,
                      seed=case["seed"],verification="FULL",historic_id="ACT2-0 confirm-v1"),
                      raw=record["raw"],candidate_display=display_result["paths"],native_replay=report["observer"],
                      coverage=count, new_checks=record["receipt"],decision_sha256=label_hash,
                      focus=dict(final_entry=case["entry_step"],final_action=case["end_step"],
                                 final_search_steps=[q["step"] for q in data["search"]
                                    if case["entry_step"]<=q["step"]<=case["end_step"]]))
        json_write(folder/"evidence.json",evidence)
        summaries.append(dict(case=label,coverage=count,physical_paths=len(resolved)))
        one,two=end_positions(data)
        f=data["observed"]["actions"][0]["before"]["run"]
        resources=f"{case['entry_hp']}/{f['max']} HP，{len(f['deck'])} 张，{len(f['relics'])} 遗物，{len(f['potions'])} 药水"
        result_text=f"胜，{case['final_hp']} HP" if case["win"] else "死亡"+( f" · Z={case['terminal_progress']:.3f}" if "terminal_progress" in case else "")
        forks=sum(len([o for o in (row.get('ov') or {}).get('candidates',[]) if o['action'].startswith('Move')])>1 for row in data["run"]["rows"])
        x=dict(case=label,seed=case["seed"],act1=one,act2=two,enemy=names.encounter(case["encounter"]),
               resources=resources,result=result_text, card_rewards=count["rewards"], route_forks=forks)
        docs.append(x)
        roster.append((f"[{label}]({label}/00-decisions.md)",case["seed"],one,two,x["enemy"],resources,result_text,
                     f"卡奖 {count['reward_faces']}/{count['rewards']}，B-XL {count['bxl']}，Actor {count['actor']}/{count['combat']}，完整搜索候选 {count['complete_options']}",
                     f"[构筑]({label}/01-build.md) · [战斗]({label}/02-combat.md) · [搜索]({label}/03-search.md) · [证据]({label}/evidence.json)"))
        if label=="case-01":
            write(root/"case-01-complete.md",standalone(pages))
    assert len(roster)==12 and len(available)>0
    table=md_table(("决策题","种子","第一幕","第二幕","最终遭遇","战前构筑与资源","真实结算","完整性及覆盖","结果与复现"),roster)
    write(root/"case-index.md","# 案例索引 · 结果视图\n\n想先判断动作的读者从 [入口](README.md) 选择决策题，可直接跳到 `00-decisions.md`。\n\n"+table)
    gl,refs=glossary(names,available,root)
    write(root/"cards.md",gl)
    json_write(root/"selection.json",selection)
    unique={x["path"]:x for x in refs+[pin(ENEMY_SOURCE),pin(names.core)]}
    json_write(root/"materials.json",dict(capture=pin(result),display=pin(ROOT/displays/"result.json"),
        roster=docs, coverage=summaries, mechanics=sorted(unique.values(),key=lambda r:r["path"]),
        localized_names={p.name:sha(p) for p in (Path(REPO)/"localization_zhs").glob("*.json")
                         if p.stem in names.lang}, reward_kinds=len(available)))
    print(f"Rendered {len(docs)} dossiers, {len(available)} reward card kinds")


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--capture",default="panel-v2")
    cli.add_argument("--displays",default="candidate-display-v1")
    cli.add_argument("--output",type=Path,default=HERE)
    args=cli.parse_args()
    render(args.capture,args.displays,args.output.resolve())


if __name__=="__main__":
    main()
