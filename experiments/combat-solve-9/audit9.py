"""Separate reader, full native replay, complete menus and unfiltered math successor laws."""
from battle9 import *
from cold8 import effect,material
from scope8 import restored,compare8,edge8
from fractions import Fraction
from copy import deepcopy
def clean(z):
    return {k:v for k,v in z.items()if k!='ns'}
def verify_native(h,u,r,x,seq,z,host,rerun,more=False,resolve=None):
    g=Game8(restored(r,seq[0]));s=g.init
    walk=total=0
    forecast=[];calls=Counter();effects=[];diagnostics=[]
    assert z['off']==0 and z['bills']==z['paid']
    for stage,q in enumerate(z['quotes']):
        a=z['arm']
        if a!='r':
            cfg=CONFIG[resolve(a,stage) if resolve else a]
            assert q['options'][0][1:3]==[q['base'],q['base_len']]
            assert len(set((k[0],k[1])for k in q['map']))==q['edits']
            calls['quos']+=1
            calls['changed']+=q['winner']!=q['anchor']
            calls['steps']+=q['tested']
            calls['accepted']+=q['edits']
            calls['aborted']+=q['cut']+q['unfinished']
            if stage:
                prev=z['quotes'][stage-1]
                matches=[t for t in prev['map'] if t[:2]==[0,q['key']]]
                if matches:
                    calls['forecast']+=1
                    calls['kept']+=int(matches[0][2:]==[q['word'],q['size']])
            revised=q['winner']!=q['anchor']
            if rerun or revised:
                assert clean(policy(host,g,s,cfg))==clean(q)
                calls['computed']+=1
            if more and revised:
                # Fixed alternative set, disjoint deterministic shifts, same screen.
                # Not consulted by the behavior policy or used for selection.
                shifts=[]
                for salt in (0xa305fa,0x891d114):
                    t=policy(host,g,s,cfg+[salt])
                    assert [f[:5]for f in t['options']]==[f[:5]for f in q['options']]
                    costs={f[0]:f[5]for f in t['options']}
                    shifts.append(costs[q['anchor']]-costs[q['winner']])
                diagnostics.append(dict(stage=stage,fit=q['before']-q['after'],rerun=shifts,n=cfg[10]))
        elif rerun:
            new,_=quote(g,s,u,a,stage)
            assert raw(material(new))==raw(material(q))
            calls['computed']+=1
        assert q['path']
        for offset,action in enumerate(q['path']):
            f,nxt=seq[walk:walk+2]
            menu=compare8(g,s,u,f)
            idx=menu[action]
            assert idx==z['tape'][walk]and action==z['codes'][walk]
            assert f['board']['turn']==z['turns'][walk]
            effects.append(effect(f,idx))
            y,c,w,d=edge8(g,s,action,u,f['board']['hp'],nxt)
            assert 0<w<=d and Fraction(w,d)==Fraction(*z['law'][walk])and c==z['bills'][walk]
            if offset+1<len(q['path']):
                assert y is not None and d==w
                if a!='r':assert not y[27] and not y[138] and not y[243] and y[79]!=2
            total+=c;walk+=1;s=y
    assert walk==len(z['tape'])==len(z['codes'])and s is None and total==z['loss']
    return dict(count=walk,calls=dict(calls),effects=effects,diagnostics=diagnostics)
def audit_batch(label,version='cold',resolve=None):
    lock=load(label+'/lock.json')
    assert lock['binary']==hashfile(EXE)
    assert all(hashfile(HERE/path)==h for path,h in lock['code'].items())
    assert lock['configs']=={k:CONFIG[k]for k in lock['arms']if k not in 'Pr'}
    pool={r['rank']:r for r in authorized()}
    rows=[pool[a['rank']]for a in lock['sample']]
    assert [key(r)for r in rows]==[t['key']for t in lock['sample']]
    assert [r['rank']for r in rows[1:]]==roster(lock['group'])
    data=actual(rows);bind8()
    reader=Host();counts=Counter()
    try:
        with worker8('end8')as u,engine()as h:
            admits(rows,data,u)
            for i,r in enumerate(rows):
                if not i:continue
                name=f'{label}/{i}.gz'
                rawdata=load(name)
                dest=f'{version}/{label}/{i}.gz'
                if (OUT/dest).exists():continue
                x=data[r['entry']]
                out=dict(sha=hashfile(OUT/name),key=key(r))
                assert rawdata['key']==key(r)
                for wave in ('results','repeat'):
                    if wave not in rawdata:continue
                    out[wave]={}
                    for arm,z in rawdata[wave].items():
                        unit={}
                        try:
                            assert arm==z['arm'] and not z.get('error')
                            seq=replay(reader,r,x,z)
                            effects=[effect(a,k)for a,k in zip(seq[:-1],z['tape'],strict=True)]
                            unit.update(loss=sum(sum(max(0,x-y)for x,y in t['paid'])for t in seq[1:]),
                                settled=seq[-1]['settled'],tape=sha(raw(z['tape'])),effects=effects,count=len(effects))
                            if arm!='P':
                                rerun=wave=='results'and(lock['group']=='transfer' or i<=2)
                                result=verify_native(reader,u,r,x,seq,z,h,rerun,wave=='results',resolve)
                                assert effects==result['effects']
                                unit.update(result)
                                if wave=='results'and arm=='r':
                                    unit['side']=variation(reader,u,r,x,seq,z,i)
                            unit.update(ok=True)
                        except Exception:
                            unit.update(ok=False,err=traceback.format_exc()[-1600:])
                            print('audit fault',label,i,arm,unit['err'][-400:])
                        out[wave][arm]=unit;counts[unit['ok']]+=1
                store(dest,out)
                if i%8==0 or i==len(rows)-1:print(label,i,counts)
    finally:reader.close()
    assert not counts[False],counts
if __name__=='__main__':audit_batch(*sys.argv[1:])
