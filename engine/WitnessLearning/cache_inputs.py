"""Replay archived decisions once and retain only selected packed R3 public input frames."""
import struct
import time
from collections import Counter
from native_jobs import *

# Frozen CrossZone.Reader column layout. Training decodes the very same bytes with prior.Reader.
WIDTH=(2,4,4,1,2,8,4,12,2,12,8)
def frame(data,pos):
    start=pos;choice,lp,val,reward,combat=struct.unpack_from("<IfffB",data,pos);pos+=17
    physical=None
    for col,width in enumerate(WIDTH):
        size,=struct.unpack_from("<I",data,pos);pos+=4
        if col==7:physical=list(struct.iter_unpack("<iii",data[pos:pos+size*width]))
        pos+=size*width
    assert combat and pos<=len(data)
    return choice,physical,struct.pack("<IfffB",choice,0.,0.,0.,1)+data[start+17:pos],pos

def preparation(ep,i,end):
    if i+1>=end:return False
    s,t=ep["steps"][i:i+2]
    taps=[c for k,c in ep["boundaries"] if k==i]
    after=taps[0]["board"] if taps else t["board"]
    before=s["board"]
    power=False
    import re
    idx=re.search(r"hand_idx: (\d+)",s["action"])
    if s["action"].startswith("PlayCard") and idx:
        card=ep["cards"][before["hand"][int(idx[1])]]
        power=card["card_type"]=="Power" and before["powers"]!=after["powers"]
    return bool(after["energy"]>before["energy"] or power or
                (s["action"]!="EndTurn" and bool(Counter(after["hand"])-Counter(before["hand"]))))

def build(part,ds,w):
    tick=time.perf_counter()
    rows=gz(CACHE/(part+"-routes.json.gz"))
    def location(row):
        cid=ds.db.execute("select coll from episode where part=? and id=?",(part,row["episode"])).fetchone()[0]
        return cid,ds._archive(cid).index["episodes"][row["episode"]][0]
    order=sorted(range(len(rows)),key=lambda i:location(rows[i]))
    counts=Counter();maxerr=0.;metadata=[]
    dest=CACHE/(part+".bin")
    with dest.with_suffix(".writing").open("wb") as binary:
        for off in range(0,len(order),8):
            batch=order[off:off+8];records=[];jobs=[]
            for ix in batch:
                route=rows[ix];item=ds.source(part,route["episode"]);ep=item["episode"]
                base=ds.source(part,route["base_episode"])["episode"]
                if off==0:
                    witness=ds.route(part,route["signature"],route["episode"])
                    assert witness["begin"]==route["begin"] and witness["end"]==route["end"]
                j=dict(item["job"],prefix=item["root"]["prefix"],script=script(ep,len(ep["steps"])),
                       sample=True,eval=False,audit_menu=True,witness=False)
                jobs.append(j);records.append((ep,base))
            for ix,job,(ep,base),directory in zip(batch,jobs,records,w.collect(jobs),strict=True):
                route=rows[ix]
                row=js(directory/"episodes.json")[0];data=(directory/"rollout.bin").read_bytes()
                assert row["valid"] and row["script_hits"]==row["steps"]==len(ep["steps"])
                assert (row["actions_hash"],row["settled"],row["reward"])==(ep["hash"],ep["settled"],ep["reward"])
                greedy={s["key"]:s["native"] for s in base["steps"]}
                pos=0;rr=[]
                for i,(s,menu) in enumerate(zip(ep["steps"],row["menus"],strict=True)):
                    chosen,physical,raw,pos=frame(data,pos)
                    assert chosen==s["chosen_slot"] and [list(p) for p in physical]==s["physical"]==menu[3]
                    assert s["menu"][chosen]==s["full_menu"][s["native"]]==s["action"]
                    if not route["begin"]<=i<route["end"]:continue
                    err=max(abs(x-y) for x,y in zip(menu[0],s["logits"],strict=True))
                    assert err<4e-5,(ep["id"],i,err)
                    maxerr=max(maxerr,err)
                    g=greedy.get(s["key"]);gi=next((j for j,p in enumerate(physical) if p[2]==g),None)
                    rr.append(dict(key=s["key"],chosen=chosen,native=s["native"],physical=[p[2] for p in physical],
                            logits=s["logits"],prob=s["prob"],greedy=gi,prep=preparation(ep,i,route["end"]),
                            temperature=job["temperature"]))
                    binary.write(raw);counts["states"]+=1;counts["actions"]+=len(physical)
                assert pos==len(data) and len(rr)==route["end"]-route["begin"]
                metadata.append(dict(route=ix,steps=rr));counts["replayed_steps"]+=row["steps"]
            if off%256==0:print(part,off,len(rows),flush=True)
    dest.with_suffix(".writing").replace(dest)
    zipout(CACHE/(part+"-labels.json.gz"),metadata)
    save(RUN/(part+"-cache.json"),dict(counts=counts,seconds=time.perf_counter()-tick,replay_logit_error=maxerr,
                                      packed=assets.entry(dest)))
if __name__=="__main__":
    ds=Dataset()
    with workers() as w:
        for part in ("validation","learning"):build(part,ds,w)
    ds.close()
