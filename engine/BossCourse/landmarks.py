"""Retrospective mechanism labels at their first observed physical decision; future labels stay separate."""
from collections import defaultdict
from common import *
from replay import episode,script
from library import GROUPS

def names(enc,ai,en):
    seen=set()
    if enc=="TEST_SUBJECT_BOSS":
        for k,h,m in en:
            if k=="TestSubject" and m in (212,313):seen.add("form2")
            if k=="TestSubject" and m==313:seen.add("form3")
    if enc=="KAISER_CRAB_BOSS":
        seen.update(k+"-down" for k,h,m in en if k in ("Crusher","Rocket") and h==0)
    if enc=="QUEEN_BOSS" and any(k=="Queen" and count>=1 for k,count,m in ai):seen.add("escort-death-flag")
    if enc=="KNOWLEDGE_DEMON_BOSS" and any(k=="KnowledgeDemon" and count>=3 for k,count,m in ai):seen.add("curse-counter-3")
    if enc=="THE_INSATIABLE_BOSS" and any(m=="SALIVATE" for k,count,m in ai):seen.add("salivate-telegraphed")
    if enc=="AEONGLASS_BOSS" and any(m=="INCREASING_INTENSITY_MOVE" for k,count,m in ai):seen.add("intensity-telegraphed")
    return seen

def main():
    roots={r["id"]:r for r in read(WORK/"course-roots.json.gz")}
    result={}
    with pool("latest","observed-landmarks") as w:
        for group in GROUPS:
            row=read(WORK/("attempts-"+group+".json.gz"))["attempts"]
            for i in range(0,len(row),32):
                batch=[episode(r["id"]) for r in row[i:i+32]];jobs=[]
                for ep in batch:
                    j=fight(roots[ep["root"]],ep["policy"]["pct"]);j.update(script=script(ep,len(ep["steps"])),prune=False);jobs.append(j)
                for ep,r in zip(batch,run(w,jobs)):
                    assert r["actions_hash"]==ep["hash"] and r["script_hits"]==len(ep["steps"]) and r["reward"]==ep["reward"]
                    turns={t:ai for t,h,b,p,ai in r["turns"]};seen=set();marks=[]
                    for pos,s in enumerate(ep["steps"]):
                        board=s["board"]
                        en=[(e["kind"].split('"')[1],e["hp"],e["max_hp"]) for e in board["enemies"]]
                        current=names(ep["enc"],turns.get(board["turn"],[]),en)
                        for key in sorted(current-seen):marks.append([pos,key])
                        seen|=current
                    result[ep["id"]]=dict(first_observed=marks,turns=r["turns"],trace=r["trace"],terminal=r["settled"])
    write(WORK/"landmarks.json.gz",result)
if __name__=="__main__":main()
