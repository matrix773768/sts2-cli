"""Restore every entry independently; compare unforced public menus and replay the original fighting tape."""
from collect import *

def main():
    donor=zipped(LOG/"donor-observed.json.gz")
    roots=read(OUT/"fight-entries.json")
    with worker("u4096",count=1) as w:
        original=rows(w,[dict(CAP["job"],witness=True)])[0]
    assert original["tape"]==donor["tape"]
    captures={r["floor"]:[] for r in roots}
    for tag in MODELS:
        with worker(tag) as w:
            group=runs(w,[dict(fight(root),witness=True,one_step=True) for root in roots])
        for root,r in zip(roots,group):
            ref=original["detail"][root["pos"]]
            seen=r["detail"][0]
            for k in ("board","full_menu","key","enemy_ids"):assert ref[k]==seen[k],(tag,root["floor"],k)
            captures[root["floor"]].append(tag)
    out=[]
    with worker("u4096") as w:
        jobs=[];segments=[]
        for root in roots:
            seg=[original["detail"][x["i"]] for x in donor["detail"] if x["floor"]==root["floor"] and "board" in x]
            segments.append(seg)
            jobs.append(dict(fight(root),witness=True,script=[[a["key"],a["native"]] for a in seg]))
        for root,seg,g in zip(roots,segments,runs(w,jobs)):
            assert g["script_hits"]==len(seg)==len(g["detail"])
            assert all(a["key"]==b["key"] and a["native"]==b["native"] for a,b in zip(seg,g["detail"]))
            assert g["status"]=="BattleVictory" and g["settled"]==[next(s for s in donor["settled"] if s["floor"]==root["floor"])]
            out.append(dict(floor=root["floor"],enc=root["enc"],prefix_length=len(root["prefix"]),
                root_public_key=seg[0]["key"],models_matching_full_board_menu_and_enemy_ids=captures[root["floor"]],
                original_combat_steps=len(seg),all_menu_keys_and_actions_equal=True,settled=g["settled"][0],
                hp=g["final_hp"],potions=g["potions_used"],rounds=g["round"]))
    pretty(OUT/"root-validation.json",out)

if __name__=="__main__":main()
