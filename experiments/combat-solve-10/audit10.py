"""Cold native reader. No decision may consult this file."""
from native10 import *
from cold8 import effect,material
from scope8 import restored,compare8,edge8
from fractions import Fraction
import traceback

def alternative(h,g,s,q,config,extra=()):
    paths=menu(q,*extra)
    values=[]
    for salt in (0x98faeb,0x71deca):
        cf=config.copy();cf[-1]=salt;cf[6]=32
        z,work=rescore(h,g,s,cf,paths)
        assert not work['cuts']
        values.append(z)
    return dict(paths=paths,values=values,n=32)
def verify(u,r,seq,z,h,rerun,configs,reference,more):
    g=b.Game8(restored(r,seq[0]));s=g.init
    walk=total=0
    effects=[];calls=Counter();tests=[]
    assert z['off']==0 and z['bills']==z['paid']
    for stage,q in enumerate(z['quotes']):
        a=z['arm']
        if a!='r':
            cfg=configs[a]
            assert q['path']==list(q['pool'][q['winner']][0].to_bytes(q['pool'][q['winner']][1],'little'))
            assert len(set(v[0]for v in q['changes']))==len(q['changes'])
            assert len(menu(q))==len(q['pool'])
            assert not q['cuts']
            if rerun:
                assert check(query(h,g,s,cfg))==check(q)
                calls['computed']+=1
            alt=reference.get((walk,q['key']))
            if alt:
                assert q['signals']==alt['signals'] and q['pool'][:q['initial']]==alt['pool'][:alt['initial']]
                for j,path in enumerate(menu(q)):
                    if path in menu(alt)and len(menu(q))>1 and len(menu(alt))>1:
                        assert q['values'][j]==alt['values'][menu(alt).index(path)]
            if more and q['added']and (q['signals']or q['winner']>=q['initial']):
                tests.append(dict(stage=stage,ref=bool(alt),walk=walk,**alternative(h,g,s,q,cfg,[alt] if alt else [])))
            if (a=='D' and stage==0 or a in 'BC' and q['signals']) and more:
                store(f"observed/{r['rank']}/{a}-{stage}.gz",dict(code=list(g.code),state=list(s)))
        elif rerun:
            new,_=b.quote(g,s,u,a,stage)
            assert raw(material(new))==raw(material(q))
            calls['computed']+=1
        for offset,act in enumerate(q['path']):
            f,nxt=seq[walk:walk+2]
            allowed=compare8(g,s,u,f)
            idx=allowed[act]
            assert idx==z['tape'][walk]and act==z['codes'][walk]and f['board']['turn']==z['turns'][walk]
            effects.append(effect(f,idx))
            y,c,w,d=edge8(g,s,act,u,f['board']['hp'],nxt)
            assert 0<w<=d and Fraction(w,d)==Fraction(*z['law'][walk])and c==z['bills'][walk]
            if offset+1<len(q['path']):
                assert y is not None and d==w
                if a!='r':assert not y[27] and not y[138] and not y[243] and y[79]!=2
            total+=c;walk+=1;s=y
    assert walk==len(z['tape'])==len(z['codes'])and s is None and total==z['loss']
    return dict(calls=dict(calls),effects=effects,tests=tests)

def peer(z,w,arm):
    # Compare B/C only on a shared observed history. Never compare a hidden suffix.
    alt={}
    if not w:return alt
    i=0
    for q in w['quotes']:
        if z['hashes'][:i+1]!=w['hashes'][:i+1]:break
        alt[i,q['key']]=q;i+=len(q['path'])
    return alt
def run(label):
    lock=load(label+'/lock.json')
    assert lock['binary']==hashfile(OUT/'rejected/solve-ten.exe' if label=='trial'else EXE)
    assert lock['weights']==hashfile(DOC/'WEIGHTS.txt')
    assert lock['upstream']==hashfile(S9/'battle9.py')
    if label!='trial':
        assert all(hashfile(HERE/path)==v for path,v in lock['code'].items())
        assert lock['protocol']==hashfile(DOC/'DESIGN.md')
    rows=get([a['rank']for a in lock['sample']])
    assert info(rows)==lock['sample']and [r['rank']for r in rows[1:]]==group_ids(label)
    data=b.actual(rows);bind8()
    reader=b.Host();counts=Counter()
    try:
        with worker8('end8')as u,engine()as h:
            b.admits(rows,data,u)
            for i,r in enumerate(rows):
                if not i:continue
                name=f'{label}/{i}.gz'
                record=load(name)
                dest=f'cold/{label}/{i}.gz'
                if (OUT/dest).exists():continue
                x=data[r['entry']]
                out=dict(sha=hashfile(OUT/name),key=key(r))
                assert record['key']==key(r)
                for wave in ('results','repeat'):
                    if wave not in record:continue
                    out[wave]={}
                    for arm,z in record[wave].items():
                        unit={}
                        try:
                            assert arm==z['arm']and not z.get('error'),z.get('error')
                            seq=b.replay(reader,r,x,z)
                            effects=[effect(a,k)for a,k in zip(seq[:-1],z['tape'],strict=True)]
                            unit.update(loss=sum(sum(max(0,x-y)for x,y in t['paid'])for t in seq[1:]),
                                settled=seq[-1]['settled'],tape=sha(raw(z['tape'])),effects=effects,count=len(effects))
                            if arm!='P':
                                first=wave=='results'
                                rerun=first and (label!='trial'or i<=2)
                                partner={'C':'B','B':'C','U':'L','L':'U','c':'b','b':'c'}.get(arm)
                                side=peer(z,record[wave].get(partner),arm)
                                more=first and arm in 'CBUcbLD'
                                result=verify(u,r,seq,z,h,rerun,lock['configs'],side,more)
                                assert effects==result['effects']
                                unit.update(result)
                                if first and arm=='r':
                                    unit['side']=b.variation(reader,u,r,x,seq,z,i)
                            unit.update(ok=True)
                        except Exception:
                            unit.update(ok=False,err=traceback.format_exc()[-1600:])
                            print('audit fault',label,i,arm,unit['err'][-400:])
                        out[wave][arm]=unit;counts[unit['ok']]+=1
                store(dest,out)
                print(label,i,counts)
    finally:reader.close()
    assert not counts[False],counts
if __name__=='__main__':run(*sys.argv[1:])
