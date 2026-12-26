"""Post-freeze declarations. The policy, engine and controller remain pinned."""
from real1 import *
from qa1 import case,diagnose
def unseen():
    f=frozen();assert pinned(f)
    c=f['unseen_combo']
    lab=Probe('g3');other=Probe('g3');m=Auto();rng=random.Random(2125)
    base=iter(pool1('diag')[slice(*c['seeds'])]);t=time.monotonic();result=[]
    try:
        for j,add in enumerate(c['after_lock']):
            for y in range(c['per']):
                s=next(base);i=c['enemies'][y%4];inp=case(s,i,add)
                initial,=lab(**inp)
                rec=dict(group=j,inp=inp,screen=screen(initial,True),i=i,s=s);result.append(rec)
                try:
                    rec['actual']=course(lab,m,inp,send,Game)
                    rec['test']=diagnose(lab,other,m,inp,add,y<4,rng)
                except Exception:
                    rec['error']=traceback.format_exc()[-1400:];print(j,y,rec['error'][-450:],flush=True)
                assert m.p.poll()is None and m.more.p.poll()is None
            print(j,len(result),sum('actual'in u for u in result),sum('test'in u for u in result),time.monotonic()-t,flush=True)
    finally:
        for x in (lab,other,m):x.close()
    put1('qa/after.gz',dict(rows=result,seconds=time.monotonic()-t,lock=hashfile(M/'freeze.json')))
def extra():
    assert pinned(frozen())
    part='probe'
    selected=[y for y in cases('dev0',part,'main')if y['new']['admit']][:8]
    points=inputs(part,[y['rank']for y in selected])
    _,_,guard=authorized(part)
    lab=Bound(guard);other=Bound(guard);m=Wide('w4')
    t=time.monotonic();rng=random.Random(2126);rows=[]
    try:
        for y in selected:
            pt=points[y['rank']];lab.bind(pt);other.bind(pt)
            rec=dict(meta=y);rows.append(rec)
            try:rec.update(diagnose(lab,other,m,pt['request'],[],True,rng))
            except Exception:
                rec['error']=traceback.format_exc()[-1400:];print(y['rank'],rec['error'][-450:],flush=True)
            assert m.p.poll()is None
    finally:
        for x in (lab,other,m):x.close()
    print('extra',len(rows),sum('fan'in u for u in rows),sum(len(u.get('fan',()))for u in rows),time.monotonic()-t)
    put1('qa/extra.gz',dict(rows=rows,seconds=time.monotonic()-t,lock=hashfile(M/'freeze.json')))
if __name__=='__main__':
    for cmd in sys.argv[1:]:{'unseen':unseen,'extra':extra}[cmd]()
