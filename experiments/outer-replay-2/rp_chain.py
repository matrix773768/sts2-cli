"""One stream substitution on the map, then both encounters with real settlement."""
from rp_labs import *
from functools import lru_cache
from hashlib import sha256 as digest


def point(w):
    fight=next(f for f in w["settled"] if f["boss"]==3)
    pos=fight["entry_step"]-1
    row=next(t for t in w["rows"] if t["step"]==pos)
    assert row["ov_pre"]["phase"]=="MapChoice" and row["menu"][row["action"]].startswith("Move {")
    return row


def stream(tag,seed,k):
    group=f"RP2/v1/{tag}/{seed}/{k}"
    numbers=[int.from_bytes(digest((group+"/"+name).encode()).digest()[:8],"little") for name in ("engine","conditional")]
    return numbers[0],numbers[1]%2100000000+12345


def resources(s):
    return {k:s[k] for k in ("hp","max","gold","potions","potion_slots","native_counters")}|dict(
        structure=group(s),instances=sig([s["deck"],s["instances"]]))


def execute(lab,ref,who,tag,index,home,data=None,policy_key=None):
    origin=old_record(ref) if data is None else data
    assert origin["verified"] and origin["status"] in ("Death","Victory")
    w=origin["world"]
    seed=origin["seed"]
    row=point(w)
    pos=row["step"]
    state=row["ov_pre"]
    key,actor=stream(tag,seed,index)
    if policy_key is not None:
        actor=policy_key
    assert actor!=seed
    lab.actor=actor
    lab.draw=(seed,state["floor"],key)
    lab.who=who
    record=lab.play(actor,prefix_choice(w,pos+1),w["tape"][:pos])
    lab.draw=None
    assert record["verified"] and not record["result"]["invalid"]
    assert record["status"] in ("Death","Victory")
    observed=record["world"]
    assert observed["tape"][:pos+1]==w["tape"][:pos+1]
    assert point(observed)["ov_pre"]==state and point(observed)["rp_rng"]==row["rp_rng"]
    assert observed["rr_entries"][0][0]==pos+1
    marks=label(record)
    records=[]
    for m in marks:
        slot=m["boss"]
        fight=next(f for f in observed["settled"] if f["boss"]==slot)
        before=next(t for t in observed["rows"] if t["step"]==m["step"]-1)
        entry=next(t["entry"] for t in observed["ov_fights"] if t["step"]==m["step"])
        assert before["ov_pre"]["phase"]=="MapChoice" and before["menu"][before["action"]].startswith("Move {")
        finish=fight["actions"][-1][0]+1
        after=observed["ov_end"] if finish==observed["steps"] else next(t["ov_pre"] for t in observed["rows"] if t["step"]==finish)
        records.append(dict(mark=m,before=resources(before["ov_pre"]),entry=resources(entry),
            after=resources(after),play=sig(fight["actions"]),drink=sum(x[2].startswith("DrinkPotion") for x in fight["actions"]),
            discard=sum(x[2].startswith("DiscardPotion") for x in fight["actions"])))
    assert len(records)==1+int(marks[0]["won"]) and (record["status"]=="Victory")==bool(len(marks)==2 and marks[1]["won"])
    post=[(s["step"],s["menu"][s["action"]]) for s in observed["rows"] if s["step"]>=pos]
    assert len(post)==len(records) and all(x.startswith("Move {") for _,x in post)
    raw=put(home/f"{index}.json.gz",record)
    return dict(origin=ref,seed=seed,tag=tag,index=index,actor=actor,key=str(key),who=who,cut=pos,
         before=sig(state),moves=post,bouts=records,win=record["status"]=="Victory",trace=sig(observed["tape"]),
         cpu=record["cpu_run"]+record["cpu_proof"],proof=record["cpu_proof"],wall=record["total_s"],
         steps=observed["steps"]-pos,profile=record["search"],ref=raw,adjusted=len(record["resource"]),
         changed=sum(m["old"]!=m["choice"] for m in record["resource"]))


def pilot(tag):
    h=JOB/"chain"/tag
    roots=freeze_roots()
    ref=roots["second"]["positive"]
    lab=Lab2(h/"runtime",chain=True)
    try:
        rows=[]
        for i,who in enumerate((STOCK,STOCK,STOCK,BELT,TAIL)):
            k=[0,1,0,0,0][i]
            t=execute(lab,ref,who,tag,k,h/str(i))
            print(t["seed"],who,k,t["trace"][:10],[x["mark"]["z"] for x in t["bouts"]],t["changed"],flush=True)
            rows.append(t)
        assert rows[0]["bouts"]==rows[2]["bouts"] and rows[0]["trace"]==rows[2]["trace"]
        assert rows[0]["key"]!=rows[1]["key"] and rows[0]["trace"]!=rows[1]["trace"]
        assert rows[0]["bouts"][0]["entry"]==rows[1]["bouts"][0]["entry"]
        print(put(h/"passed.json",dict(rows=rows)))
    finally:
        lab.close()


if __name__=="__main__":
    pilot(sys.argv[1])
