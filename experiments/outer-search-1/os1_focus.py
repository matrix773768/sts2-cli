"""Post hoc locations of the independently observed 11-00 effect. Never used to assign actions."""
from os1_effects import *
from os1_audit import load
from os1_policy import cards


def analyze():
    active()
    events=[]
    verified=Counter()
    summary={}
    for phase in ("main","end"):
        base,full=(rows(phase+"-"+k) for k in ("raw","all"))
        other=[rows("main-"+k) for k in ("first","later")] if phase=="main" else []
        for s,r in full.items():
            a=base[s]
            if not a["ok"] or not r["ok"] or not r["first"]:
                continue
            u=r["first"]
            t,f,act=u["first"],u["floor"],u["act"]
            region="before" if f<16 else "boundary" if act==1 and f==16 else "after"
            effects=[a["win"],r["win"]]+[bit(d[s]) for d in other]
            transition=None
            if region=="boundary":
                if verified["count"]%64==0:
                    active()
                w,_,_=load(phase+"-raw",s)
                m=next(m for m in w["menus"] if m["step"]==t)
                assert sig(m)==u["root"] and sig(w["tape"][:t])==u["prefix"] and cards(m)
                assert m["public"]["act"]==1 and m["public"]["floor"]==16
                assert a["act1"]==r["act1"]==w["metrics"]["a1_boss"]==1
                assert w["boss"][0][0]==1
                pos=m["public"]["pos"]
                following=next((d for d in w["choices"] if d[0]>t and d[1]==2),None)
                transition=[pos,w["boss"][0][2]["boss"],following[0] if following else None]
                verified.update(count=1,act2_after=int(following is not None),on_boss_row=int(pos[1]==16))
            events.append([s,phase,region,act,f,u["from_card"],u["to_card"],effects,transition])
    for phase in ("main","end","combined"):
        subset=[r for r in events if phase in ("combined",r[1])]
        groups={}
        for key in ("before","boundary","after","other_card","perfected"):
            items=[r[7] for r in subset if r[2]==key or
                (key=="other_card" and r[6]!="PerfectedStrike") or (key=="perfected" and r[6]=="PerfectedStrike")]
            assert items and all(None not in v for v in items)
            y=np.array([v[:2] for v in items])
            x=y[:,1]-y[:,0]
            z=dict(n=len(y),totals=y.sum(axis=0).tolist(),gain=int((x>0).sum()),loss=int((x<0).sum()),
                net=int(x.sum()),interval=bootstrap(x[:,None])[0])
            if phase=="main":
                a,d,b,c=np.array(items).T
                z["first"]=dict(once=int(b.sum()),later=int(c.sum()),
                   intervals=dict(zip(("first_raw","later_raw","all_first","interaction"),
                   bootstrap(np.column_stack((b-a,c-a,d-b,d-b-c+a))))))
            groups[key]=z
        summary[phase]=groups
    fixed(JOB/"comparisons/focus-events.json.gz",events)
    fixed(JOB/"comparisons/focus.json",dict(analysis="exploratory after seeing both 11 and 00 arms",
        events=pin(JOB/"comparisons/focus-events.json.gz"),verified=verified,groups=summary))
    print(verified,summary["main"]["boundary"],flush=True)


if __name__=="__main__":
    analyze()
