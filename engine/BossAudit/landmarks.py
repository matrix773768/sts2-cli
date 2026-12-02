"""Extract interpretable, encounter-specific milestones and early combat measurements."""
from tables import *

ph={(r["id"],r["pct"],r["sample"]):r["turns"] for r in load("phases.json.gz")}
def turns(r):return ph[r["id"],r["pct"],r["sample"]]
def ai(r):return [a for t,h,b,p,l in turns(r) for a in l]
def reached(r,tag):
    if tag=="一侧倒下":
        return won(r) or any(k in ("Crusher","Rocket") and h==0 for _,en in r["trace"] for k,h,m in en)
    if tag=="第三次诅咒":return any(k=="KnowledgeDemon" and counter>=3 for k,counter,move in ai(r))
    if tag=="进入 SALIVATE":return any(move=="SALIVATE" for _,_,move in ai(r))
    if tag=="进入强度提升":return any(move=="INCREASING_INTENSITY_MOVE" for _,_,move in ai(r))
    if tag=="随从死亡标记":return any(k=="Queen" and c>=1 for k,c,_ in ai(r))
    return any(k=="TestSubject" and m>=int(tag) for _,en in r["trace"] for k,h,m in en) or won(r)

def main():
    result=[]
    names={"KAISER_CRAB":["一侧倒下"],"KNOWLEDGE_DEMON":["第三次诅咒"],"THE_INSATIABLE":["进入 SALIVATE"],"AEONGLASS":["进入强度提升"],
           "QUEEN":["随从死亡标记"],"TEST_SUBJECT":["212","313"]}
    for s in range(2,5):
        for enc,tags in names.items():
            a=[x for x in by(panel,s) if x["enc"]==enc+"_BOSS"]
            if not a:continue
            for tag in tags:
                result.append([s,enc,tag,len(a)//8]+[" / ".join(str(sum(reached(r,tag) for r in a if r["pct"]==h and r["sample"]==m)) for h in (0,50,75,100)) for m in (False,True)])
    rows("landmarks","Boss|遭遇|机制节点|每格分母|贪心 H0 / H1 / H2 / H3 到达数|采样 H0 / H1 / H2 / H3 到达数",result)
    out=[]
    for s in range(2,5):
        a=[r for r in by(panel,s) if r["pct"]==100 and not r["sample"]]
        for label in ("0/8","≥4/8"):
            group=[r for r in a if (sum(map(won,reps[r["id"]]))==0 if label=="0/8" else sum(map(won,reps[r["id"]]))>=4)]
            fourth=[(r,t) for r in group for t in turns(r) if t[0]==4]
            def damage(r):
                en=r["trace"][0][1]
                now=next((en for t,en in r["trace"] if t==4),None)
                if now is None:return None
                if r["enc"]=="TEST_SUBJECT_BOSS":
                    first=en[0][2];k,h,m=now[0]
                    return ((first+212 if m==313 else first if m==212 else 0)+m-h)/(first+212+313)
                return 1-sum(e[1] for e in opponents(now))/sum(e[2] for e in opponents(en))
            hits=[v for r,_ in fourth if (v:=damage(r)) is not None]
            out.append([s,label,len(group),len(fourth),f"{100*avg([t[1]/r['resources']['max'] for r,t in fourth]):.1f}",f"{100*avg(hits):.1f}",
                        sum(any(t[0]>=8 for t in turns(r)) for r in group),f"{avg([r['resources']['up']/r['resources']['deck']*100 for r in group]):.1f}"])
    rows("early","Boss|满血采样胜数|根|贪心到达回合4|到达时玩家HP % 均值|回合4敌方净伤害 % 均值|到达回合8根|升级率 % 均值",out)
    if (WORK/"direct.json.gz").exists():
        obs=load("direct.json.gz");out=[]
        for s in range(2,5):
            a=by(obs,s)
            out.append([s,len(a)//8,len({r["seed"] for r in a})]+[" / ".join(str(sum(won(r) for r in a if r["pct"]==h and r["sample"]==m)) for h in (0,50,75,100)) for m in (False,True)])
        rows("directall","Boss|直接自然根|世界|贪心 H0 / H1 / H2 / H3 胜数|采样 H0 / H1 / H2 / H3 胜数",out)

if __name__=="__main__":main()
