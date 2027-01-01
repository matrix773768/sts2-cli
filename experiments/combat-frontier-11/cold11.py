"""An independent native FULL verifier, strictly outside each online driver."""
from source11 import *
import copy
def review(folder,group,front,back,part='0',parts='1'):
    panel=read(H/f'panel-{group}.gz')
    arms=['NB','BN'] if front=='cross' else read(H/f'matches/{front}/order.json')['arms']
    if group!='pilot' and front!='cross':assert verify('CONFIRM')[group]==arms
    t=tick(folder+part,True);h.setup()
    total=Counter()
    with closing(h.pv.Verify())as v:
        for idx,(r,b)in enumerate(panel):
            if idx%int(parts)!=int(part):continue
            key=r['id'];target=W/folder/(key+'.gz')
            if target.exists():total.update(read(target)['total']);continue
            e=h.entry(r,v.probe);assert e['prefix']==b
            stored={};stats=Counter();summary=[]
            for m in arms:
                z=read(W/front/m/(key+'.gz'))
                assert z['mode']==m and z['case']==r and z['b']==b and not z.get('offline')
                if back!='-':
                    zz=read(W/back/m/(key+'.gz'))
                    a1,a2=truth7.semantic(z),truth7.semantic(zz)
                    assert a1==a2,(m,key,h.compare.delta(a1,a2))
                    if 'control'not in z:
                        assert z['result']['f11']==zz['result']['f11']
                seq=tuple(truth7.lens(z)[0])
                if seq not in stored:
                    stored[seq]=(m,truth7.cold(v,e,b,z))
                    stats['unique']+=1
                share,proof=stored[seq]
                a=truth7.validate_native(z,proof)
                if back!='-':assert truth7.validate_native(zz,proof)==a
                stats.update(a);stats['submitted']+=1;stats['moves']+=len(seq)
                u=proof['native']
                summary.append(dict(id=key,mode=m,shared=share,hp=u['settled'],paid=u['paid'],drinks=u['drink'],
                    discard=u['discard'],receipt=h.sig(truth7.semantic(z)),counts=a))
                if group=='pilot'and m in ('KB','PNew','Plan'):
                    alt=copy.deepcopy(z);alt['result']['world']['tape'][0]+=1
                    try:truth7.validate_native(alt,proof)
                    except AssertionError:stats['tamper']+=1
                    else:raise AssertionError('bad move accepted')
            store(target,dict(rows=summary,total=stats,witness={a:f for a,f in stored.values()}))
            total.update(stats);tick(folder+part)
            if idx%10==0:print(idx,total['unique'],flush=True)
    log(H/(folder+part+'.json'),dict(start=t,end=tick(folder+part),stats=total))
    print(total['submitted'],total['unique'],total['moves'],total['tamper'])
if __name__=='__main__':review(*sys.argv[1:])
