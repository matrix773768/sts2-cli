from env2 import *
def prepare():
    guard()
    d=get('dev.gz')
    widths={'M':(22,8),'L':(88,24),'R':(44,8)}
    rows=[]
    for name,part in d['groups'].items():
        if name in widths:assert tuple(sum(r['room']==z for r in part) for z in ('Normal','Weak'))==widths[name]
        for r in part:
            rows.append(dict(stage=name,rank=r['rank'],donor=r['donor'],room=r['room'],enc=r['enemy'],key=r['key']))
    assert len(rows)==len({q['donor'] for q in rows})
    table('ROSTER.csv',rows)
    spec=dict(base=BASE,at=time.time(),design=pin(DOC/'DESIGN.md'),dev=pin(OUT/'dev.gz'),roster=pin(DOC/'ROSTER.csv'),
              kit=pin(OUT/'kit/COMBAT-NNUE-2.md'),prior=pin(OLD),pilot=pin(OUT/'smoke/lock.json'),
              ranges=[['scout',0,26],*[[f't{j}',26+81*j,81] for j in range(6)]],free=watch())
    print(save('schedule.json',spec))
if __name__=='__main__':prepare()
