"""Never impute a failed promise. Keep the other receipts and export the suffix without scoring it."""
from extended_read import *
from extra_pairs import NAME
import traceback
def recover():
    start()
    spec=data('recheck/later.gz')
    assert spec['exe']==binary('reval')
    for p in sorted((OUT/'fail/later').glob('*.gz')):
        path='partial/later/'+p.name
        if (OUT/path).exists():continue
        z=data('fail/later/'+p.name)
        g=spec['cases'][z['j']];r=g['r'];off=g['at']
        assert z['ticket']==extra_ticket(NAME,g,z['col'])
        vals=z['runs'];issues=[z['idx']]
        for i in z['order']:
            if vals[i]or i in issues:continue
            key=f"partial/single/{p.stem}-{i}.gz"
            if (OUT/key).exists():
                v=data(key)
                if 'failure'in v:issues.append(i)
                else:vals[i]=v
                continue
            guard()
            with closing(port.Host('reval'))as h,closing(port.Paired())as probe:
                h.paired=probe
                root=port.base(r,h.probe)
                w=g['paths'][i];opt=dict(at=off,ticket=z['ticket'])
                if i:opt.update(rule=dict(mode='reprice',at=off,anchor=g['paths'][0],word=w))
                try:v=port.run(h,root,r,opt,False)['result']
                except RuntimeError as e:
                    put(key,dict(failure=str(e),trace=traceback.format_exc(),opt=opt))
                    issues.append(i);continue
                assert strip(point(v,off))==g['prior']
                assert v['tape'][:off+len(w)]==g['prefix']+w
                if i:assert point(v,off)['resource']==dict(status='bound',committed=w)
                put(key,v);vals[i]=v
        assert len({x['public']for x in vals if x})<=1
        assert sorted(issues)==[i for i,y in enumerate(vals)if not y]
        put(path,dict(failure=digest(p),exe=spec['exe'],runs=vals,missing=issues,ticket=z['ticket']))
        print(path,issues,len(vals)-len(issues),flush=True)
def diagnose():
    # Attempt to reproduce the assertion in isolation with fault recording. This is never scored.
    start()
    spec=data('recheck/later.gz')
    os.environ['POR_FAULTS']=str(OUT/'faults')
    for p in sorted((OUT/'fail/later').glob('*.gz')):
        key='faults/later-'+p.name
        if (OUT/key).exists():continue
        z=data('fail/later/'+p.name);g=spec['cases'][z['j']];r=g['r']
        old=set((OUT/'hosts').glob('*/faults/c-*.json'))
        with closing(port.Host('reval'))as h,closing(port.Paired())as probe:
            h.paired=probe
            try:port.run(h,port.base(r,h.probe),r,z['request'],False)
            except RuntimeError:pass
            else:raise AssertionError('could not reproduce')
            found=list(set((OUT/'hosts').glob('*/faults/c-*.json'))-old)
            assert len(found)==1,found
            d=read(found[0]);a,b=d['wanted'],d['reached']
            names=[k for k in a if a[k]!=b[k]]
            v=port.frames(r,z['ticket'],d['tape'],probe,g['at'])
            assert v[-1]['board']==d['actual']and v[-2]['board']==d['before']
            put(key,dict(source=digest(p),trace=found[0].relative_to(OUT).as_posix(),
                step=d['step'],diff=names,physical=True))
            print(key,d['step'],names)
            for t,q in enumerate(v):
                if 'board'not in q or not q['board']:continue
                u=q['board']
                if u.get('top')or t>=len(v)-5:
                    print(t,u.get('turn'),[a['kind']for a in u.get('top',[])],len(u.get('bag',[])),
                       [a['kind']for a in u.get('hand',[])])
def review_partial():
    spec=data('recheck/later.gz')
    with closing(port.Paired())as probe:
        for p in sorted((OUT/'fail/later').glob('*.gz')):
            key='verified/part-later/'+p.name
            if (OUT/key).exists():continue
            z=data('fail/later/'+p.name);g=spec['cases'][z['j']];r=g['r']
            part=data('partial/later/'+p.name)
            assert part['failure']==digest(p)and part['ticket']==extra_ticket(NAME,g,z['col'])
            logs=[];work=0;hits=[]
            for i,v in enumerate(part['runs']):
                if v is None:logs.append(None);continue
                assert v['tape'][:g['at']+len(g['paths'][i])]==g['prefix']+g['paths'][i]
                assert strip(point(v,g['at']))==g['prior']
                seq=port.frames(r,z['ticket'],v['tape'],probe,g['at'])
                flags=sentinel.audit(seq,v)
                if flags:hits.append(dict(position=i,items=flags))
                logs.append(v['settled']);work+=len(v['tape'])
            put(key,dict(source='partial',sha=digest(OUT/'partial/later'/p.name),settled=logs,
                ticket=z['ticket'],work=work,hits=hits))
            print(key,work,logs)
def account():
    g=data('recheck/later.gz')['cases'];prefix=64;records=[];flags=[]
    for k in range(64):
        for j,r in enumerate(g):
            sub=f"later/{r['name']}-{k}.gz"
            broken=(OUT/'fail'/sub).exists()
            if broken:prefix=min(prefix,k)
            path=('partial/'if broken else 'recheck/')+sub
            t=data(path);x=data(('verified/part-'if broken else 'verified/')+sub)
            assert x['sha']==digest(OUT/path)and x['ticket']==t['ticket']==extra_ticket(NAME,r,k)
            assert x['settled']==[v and v['settled']for v in t['runs']]
            for h in x['hits']:
                for v in h['items']:flags.append(dict(column=k+32,case=j,position=h['position'],source=x['source'],**v))
            records.append(dict(j=j,k=k,source=x['source'],steps=x['work'],flag=len(x['hits']),
                   n=sum(v is not None for v in t['runs']),missing=sum(v is None for v in t['runs'])))
    out=[]
    for source in ['frozen','partial']:
        v=[a for a in records if a['source']==source]
        out.append(dict(label='later',source=source,blocks=len(v),**{q:sum(a[q]for a in v)for q in ['n','missing','steps','flag']},
           risk=sum(x['source']==source for x in flags),cross=sum(x['cross']for x in flags if x['source']==source),prefix=prefix))
    save(DOC/'VERIFIED-LATER.csv',out)
    if flags:save(DOC/'ALERT-LATER.csv',flags)
    print(out)
    return prefix+32
if __name__=='__main__':
    {'fill':recover,'trace':diagnose,'part':review_partial,'total':account}[sys.argv[1]]()
