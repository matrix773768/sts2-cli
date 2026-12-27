"""Post-run verification. Repeat the native tape from a cold host, then bind
every action to a cold, independent public-menu query. No timing reuse."""
from native2 import *
from fractions import Fraction
def review(label):
    t,build,student,ids=use(label)
    from cold8 import effect,material
    from scope8 import restored,compare8,edge8
    manifest=get(label+'/lock.json')
    assert manifest['model']==pin(model(student)) and manifest['exe']==pin(executable(build))
    rows=t.get(ids)
    assert t.info(rows)==manifest['sample']
    t.bind8()
    data=t.b.actual(rows)
    counts=Counter()
    reader=t.b.Host()
    try:
        with t.worker8('end8') as u,service(build,student) as h:
            t.b.admits(rows,data,u)
            for index,r in enumerate(rows):
                if index==0:continue
                f=f'{label}/{index}.gz'
                saved=get(f)
                assert saved['key']==t.key(r)
                x=data[r['entry']]
                result=dict(sha=pin(OUT/f),key=saved['key'])
                for wave in ('results','repeat'):
                    if wave not in saved:continue
                    result[wave]={}
                    for arm,v in saved[wave].items():
                        assert 'error' not in v,(r['rank'],arm,v.get('error'))
                        seq=t.b.replay(reader,r,x,v)
                        actions=[effect(frame,a) for frame,a in zip(seq[:-1],v['tape'],strict=True)]
                        fee=sum(a-b for nf in seq[1:] for a,b in nf['paid'] if a>b)
                        assert v['loss']==sum(v['bills'])==fee
                        result[wave][arm]=dict(fee=fee,acts=actions,settled=seq[-1]['settled'],dead=int(v['death']))
                        counts['runs']+=1
                        counts['moves']+=len(actions)
                        if arm=='P':
                            assert v['proof']
                            continue
                        g=t.b.Game8(restored(r,seq[0]))
                        assert v['off']==0 and v['paid']==v['bills'] and v['full']['loss']==fee
                        step=0
                        state=g.init
                        for j,q in enumerate(v['quotes']):
                            if wave=='results' and (arm in 'mG' or index<=3 or index%8==0):
                                if arm=='r':
                                    check,_=t.b.quote(g,state,u,arm,j)
                                    assert t.raw(material(check))==t.raw(material(q))
                                else:
                                    v2=send(h,'menu',dict(state=g.init,code=g.code),*state,CONFIG[arm],12,24)
                                    c=unpack(v2['D'][0])
                                    assert all(c[k]==q[k] for k in D if k not in ('gen','filter','score','neural'))
                                    assert path(c)==q['path']
                                counts['cold_decisions']+=1
                            for pos,a in enumerate(q['path']):
                                f0,f1=seq[step:step+2]
                                menu=compare8(g,state,u,f0)
                                assert a==v['codes'][step] and menu[a]==v['tape'][step]
                                state,c,w,d=edge8(g,state,a,u,f0['board']['hp'],f1)
                                assert c==v['bills'][step] and Fraction(w,d)==Fraction(*v['law'][step]) and 0<w<=d
                                if pos<len(q['path'])-1:assert state is not None and w==d
                                counts['edges']+=1
                                step+=1
                        assert state is None and step==len(actions)
                save(f'cold/{label}/{index}.gz',result)
                print('FULL replay',index,dict(counts),flush=True)
    finally:reader.close()
    save(f'cold/{label}/summary.json',counts)
if __name__=='__main__':review(sys.argv[1])
