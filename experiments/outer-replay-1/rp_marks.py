"""Progress from native openings and terminal arrays. Never reuse HP from a preceding hit."""
import math
from collections import Counter

AEON="AEONGLASS_BOSS"
QUEEN="QUEEN_BOSS"
TEST="TEST_SUBJECT_BOSS"
PLATES=(111,212,313)
NAMES={AEON:{"Aeonglass"},QUEEN:{"Queen","TorchHeadAmalgam"},TEST:{"TestSubject"}}


def progress(enemy,opening,terminal,won):
    assert enemy in NAMES
    # The raw creature list also contains friendly pets. No pet is a boss HP pool.
    opening=[v for v in opening if v[0] in NAMES[enemy]]
    start={k:m for k,h,m in opening}
    assert set(start)==NAMES[enemy] and len(opening)==len(start)
    if won:
        return dict(z=1.,stage=3 if enemy==TEST else 1,live=[],won=True)
    terminal=[v for v in terminal if v[0] in NAMES[enemy]]
    end={k:(max(0,h),m) for k,h,m in terminal}
    assert set(end)==set(start) and len(end)==len(terminal)
    assert all(0<=hp<=cap and cap>0 for hp,cap in end.values())
    if enemy==TEST:
        assert start["TestSubject"]==PLATES[0],start
        hp,m=end["TestSubject"]
        plate=PLATES.index(m)
        missing=sum(PLATES[:plate])+m-hp
        z=missing/sum(PLATES)
    else:
        assert all(v[1]==start[k] for k,v in end.items())
        # TorchHeadAmalgam carries Minion. Its removal can enrage Queen, but it
        # is not itself a necessary objective. Retain its full residual separately.
        plate=0
        target="Queen" if enemy==QUEEN else "Aeonglass"
        z=1-end[target][0]/start[target]
    assert 0<=z<=1
    return dict(z=min(z,.999999),stage=plate,live=sorted((k,v[0],v[1]) for k,v in end.items() if v[0]),
                won=False)


def label(record):
    w=record["world"]
    echo=record["proof"]["extra"]
    assert record["verified"] and echo["victory"]==(w["status"]=="Victory")
    if w["status"]=="Death":
        assert w["rr_dead"]==echo["rr_dead"] and w["rr_round"]==echo["rr_round"]
    labels=[]
    for i,f in enumerate(w["settled"]):
        if f["boss"] not in (3,4):
            continue
        initial=next(t for t in w["rr_entries"] if t[0]==f["entry_step"])
        assert initial[1:3]==[f["enc"],f["boss"]]
        trail=[v for v in echo["rr_trail"] if v[2]==f["boss"]]
        assert trail[0][0]==f["entry_step"] and trail[0][6]==initial[3]
        mark=progress(f["enc"],initial[3],echo["rr_dead"],f["win"])
        start=w["ov_fights"][i]["entry"]
        mark.update(enemy=f["enc"],boss=f["boss"],hp=f["entry"],cap=start["max"],end=f["hp"],
                    potions=f["potions"],step=f["entry_step"],n=len(f["actions"]),rounds=trail[-1][3],
                    raw=initial[3],charge=start["native_counters"],belt=start["potion_slots"])
        labels.append(mark)
    assert [f["boss"] for f in labels]==[3,4][:len(labels)]
    if len(labels)==2:
        assert labels[0]["won"]
    if w["status"]=="Victory":
        assert len(labels)==2 and all(x["won"] for x in labels)
    return labels


def check():
    assert progress(TEST,[["TestSubject",111,111]],[["TestSubject",212,212]],False)["z"]==111/636
    assert progress(TEST,[["TestSubject",111,111]],[["TestSubject",1,313]],False)["z"]==635/636
    assert progress(AEON,[["Aeonglass",100,100]],[["Aeonglass",35,100]],False)["z"]==.65
    team=[["Queen",250,250],["TorchHeadAmalgam",250,250]]
    assert progress(QUEEN,team,[["Queen",250,250],["TorchHeadAmalgam",0,250]],False)["z"]==0
    for enemy,start,end in [(QUEEN,team,team[:1]),(TEST,[["TestSubject",111,111]],[["TestSubject",1,222]]),
                            (AEON,[["Aeonglass",100,100]],[["Aeonglass",-1,150]])]:
        try:
            progress(enemy,start,end,False)
        except (AssertionError,ValueError):
            pass
        else:
            raise AssertionError("invalid terminal accepted")


if __name__=="__main__":
    check()
