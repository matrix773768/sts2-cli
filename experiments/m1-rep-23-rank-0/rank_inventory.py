"""Extract genuine ACT2-0 Legacy reward menus and portable public projections once."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
from time import perf_counter

import orjson

from rank_job import ARM, BASE, HISTORY, POLICY, PRIOR, REVIEW, open_pin, output, pin, read, save, sha

DEFENSE={"ShrugItOff","Taunt","ColossusCard","FlameBarrierCard","BloodWall","StoneArmor","TrueGrit",
         "Armaments","IronWave","Impervious","ExpectAFight","Unmovable","EvilEye","SecondWind",
         "CloakAndDagger","Backflip","SpiritOfAsh","ViciousCard"}
RESOURCES=("hp","max","gold","relics","potions","potion_slots","belt")
CARD_ACTIONS=[f"PickCardReward {{ idx: Some({i}) }}" for i in range(3)]+["PickCardReward { idx: None }"]


def read_gzip(ref):
    return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))


def defense_deck(deck):
    return sum(c["kind"] in DEFENSE or (c["block"]>0 and c["kind"]!="DefendIronclad") for c in deck)


def stage(source):
    floor=source["floor"]-(16 if source["act"]==2 else 0)
    return "early" if floor<=5 else "middle" if floor<=10 else "late"


def menu_record(row,world,seed,source,*,diagnostic_aux=False):
    menu=row["menu"]
    before=row["ov_pre"]
    step=row["step"]
    if not any(a.startswith("PickCardReward") for a in menu):
        return None,"outside"
    identities=[s for s in menu if s.startswith("PickCardReward")]
    separate=menu[4:]
    auxiliary_ok=diagnostic_aux and all(a.startswith(("DiscardPotion {", "UsePotionOutOfCombat {")) for a in separate)
    if row["mask"] is not None or identities!=CARD_ACTIONS or menu[:4]!=CARD_ACTIONS or (separate and not auxiliary_ok):
        return None,"nonstandard_menu"
    options=(row["ov"] or {}).get("candidates",[])
    if len(options)!=4 or sorted(x["id"] for x in options)!=[0,1,2,3] or not row["opts"]:
        return None,"projection_missing"
    if row["offers"]["bundles"] is not None or len(row["offers"]["cards"])!=3:
        return None,"bundle_or_card_count"
    assert world["tape"][step]==row["action"]
    cards=[]
    for i,c in enumerate(sorted(options,key=lambda c:c["id"])):
        p=c["projection"]
        if p is None:
            return None,"projection_missing"
        if any(p[k]!=before[k] for k in RESOURCES):
            return None,"resource_changing_projection"
        if p["deck"][:len(before["deck"])]!=before["deck"]:
            return None,"permanent_deck_rewrite"
        addition=p["deck"][len(before["deck"]):]
        if len(addition)!=int(i!=3):
            return None,"additional_cards"
        if i!=3 and (addition[0]["kind"]!=row["offers"]["cards"][i][0]):
            return None,"card_face_mismatch"
        cards.append(addition[0] if addition else None)
    if any(row["ov_post"][k]!=before[k] for k in RESOURCES):
        return None,"resource_changing_actual"
    if not 0<=row["action"]<4:
        return None,"historical_choice_outside_card_component"
    actual=cards[row["action"]]
    assert row["ov_post"]["deck"] == before["deck"]+([actual] if actual else []), (seed,step)
    use_defense=[c is not None and (c["kind"] in DEFENSE or c["block"]>0) for c in cards]
    strength=defense_deck(before["deck"])
    return dict(id=f"{seed}:{step}",seed=seed,step=step,act=before["act"],stage=stage(before),floor=before["floor"],
                arm=ARM,source=source,tape=world["tape"][:step],public=before,bxl=row["action"],
                offers=row["offers"],actions=menu,cards=cards,defense=use_defense,defense_count=strength,
                **({"diagnostic_auxiliary_actions":separate} if separate else {})),"admitted"


def extract(part):
    results=read_gzip(part["raw"])
    assert [r["seed"] for r in results]==part["seeds"]
    rows=[]
    rejects=Counter()
    rejected=[]
    for record in results:
        source=record["arms"][ARM]
        if not source["verified"] or source["verification"]!="FULL":
            rejects["not_full"]+=1
            continue
        assert source["result"]["arm"]=="B2-NBC" and source["variant"]==["Official","off","W"]
        world=source["world"]
        for row in world["rows"]:
            item,kind=menu_record(row,world,record["seed"],part["raw"])
            if kind=="outside":
                continue
            rejects[kind]+=1
            if item:
                rows.append(item)
            else:
                rejected.append(dict(seed=record["seed"],step=row["step"],act=row["ov_pre"]["act"],
                                     floor=row["ov_pre"]["floor"],reason=kind,menu=row["menu"],faces=row["offers"]["cards"]))
    folder=output()/"shards"
    path=folder/f'{part["part"]:05}.json.gz'
    save(path,dict(rows=rows,rejected=rejected,source=part["raw"]))
    coverage=Counter(f'{r["act"]}/{r["stage"]}/defense={any(r["defense"])}/count={"0-2" if r["defense_count"]<=2 else "3+"}' for r in rows)
    return dict(path=pin(path), menus=len(rows),counts=dict(rejects),coverage=dict(coverage),ancestors=part["seeds"])


def main():
    parse=ArgumentParser(description=__doc__)
    parse.add_argument("--workers",type=int,default=6)
    cli=parse.parse_args()
    begin=perf_counter()
    source=HISTORY/"confirm-v1/result.json"
    archived={p["path"]:p for p in read(PRIOR/"external-index.json")}
    assert archived[pin(source)["path"]]==pin(source)
    parts=read(source)["parts"]
    assert all(archived[p["raw"]["path"]]==p["raw"] for p in parts)
    review=read(REVIEW/"selection.json")["cases"]
    seeds=[s for p in parts for s in p["seeds"]]
    assert len(seeds)==len(set(seeds))==1024
    (output()/"shards").mkdir()
    rows=[]
    with ProcessPoolExecutor(max_workers=cli.workers) as pool:
        for i,row in enumerate(pool.map(extract,parts),1):
            rows.append(row)
            if i%16==0:
                print(i,len(parts),"shards",sum(r["menus"] for r in rows),"menus",flush=True)
    aggregate={k:dict(sum((Counter(r[k]) for r in rows),Counter())) for k in ("counts","coverage")}
    save(output()/"result.json", dict(base=BASE,policy=sha(POLICY),source=pin(source),shards=rows,**aggregate,
         review_seeds=[x["seed"] for x in review],ancestor_count=len(seeds),menus=sum(r["menus"] for r in rows),
         defense_categories=sorted(DEFENSE),seconds=perf_counter()-begin))


if __name__=="__main__":
    main()
