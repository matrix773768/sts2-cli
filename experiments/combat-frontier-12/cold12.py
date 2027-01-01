"""Full cold replay. Audit identical tapes once, preserving every original binding."""
import copy
from lab12 import *
import isolate12
from source11 import h,truth7
def normalize(z):
    if z['mode']!='E12':return z
    y=copy.deepcopy(z)
    jobs=0
    for row in y['result']['world']['search_log']:
        f=row.get('f6')or {}
        if not f.get('result7',{}).get('steps'):continue
        meter=f['network7']
        first=f['result7']['steps'][0]
        count=len(first['job']['indices'])
        assert len(meter)==len(f['result7']['steps'])+2
        for v in meter[1:3]:assert v[0][:2]==[1,count] and v[1]>0
        assert all(not any(k[0]==y['cfg']['key']+row['step']*100003+12031*10000000019 for k in s['job']['keys'])for s in f['result7']['steps'])
        jobs+=2
        # Keep base-job timings paired with their corresponding public stage. The two
        # extra meters above are independently verified and remain in the sealed record.
        f['network7']=meter[:1]+meter[3:]
    assert jobs==y['result']['f11'].get('Ejobs',0)
    for update in y['result']['updates']:
        if update['sim']:assert update['sim']['state']==update['state']
    return y
def test(group,front,back='-',part='0',stride='1',maxcases='0'):
    guard();h.setup()
    panel=read(W/f'panels/{group}.gz')[:int(maxcases) or None]
    arms=read(W/f'matches/{front}/order.json')['arms']if front!='cross'else ['NB','BN']
    t=time.monotonic();tot=Counter()
    with closing(h.pv.Verify())as p:
        for i,(r,b) in enumerate(panel):
            if i%int(stride)!=int(part):continue
            dst=W/f"cold/{front}/{r['id']}.gz"
            if dst.exists():continue
            seen={};summaries=[];e=h.entry(r,p.probe)
            assert e['prefix']==b
            for m in arms:
                a=read(W/f"{front}/{m}/{r['id']}.gz")
                assert a['mode']==m and a['case']==r and a['b']==b and not a.get('offline')
                z=normalize(a)
                if back!='-':
                    d=normalize(read(W/f"{back}/{m}/{r['id']}.gz"))
                    assert truth7.semantic(z)==truth7.semantic(d),(r['id'],m,h.compare.delta(truth7.semantic(z),truth7.semantic(d)))
                seq=tuple(truth7.lens(z)[0])
                if seq not in seen:seen[seq]=(m,truth7.cold(p,e,b,z))
                share,proof=seen[seq]
                counts=truth7.validate_native(z,proof)
                if back!='-':assert counts==truth7.validate_native(d,proof)
                u=proof['native']
                summaries.append(dict(id=r['id'],method=m,share=share,hp=u['settled'],win=int(u['won']),moves=len(seq),
                    paid=u['paid'],potions=u['drink'],digest=h.sig(truth7.semantic(z)),counts=counts))
            save(dst,dict(rows=summaries,proofs={k:v for k,v in seen.values()}))
            tot.update(battles=1,unique=len(seen),results=len(arms))
            if i%10==0:print(front,i,tot,flush=True);guard(False)
    print(tot,time.monotonic()-t)
if __name__=='__main__':test(*sys.argv[1:])
