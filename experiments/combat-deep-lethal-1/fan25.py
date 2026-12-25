"""Exhaust all permutations, scheduling physical runs by index ranges, retaining donor IDs."""
from six25 import *
def begin(path,slots):
    global here,data
    here=path;data=additional();boot(path,slots)
def work(job):
    key,entry,start,stop,phase=job
    s=data[entry['i']];r=s['row'];b=loadfight(r,jobs_for([r])[0][1])
    src=DL/'six';c=L.lesson(s,6,0)
    a=read(src/'trees'/entry['path']);assert c==a['case']and a['root']==sig(s)
    if phase=='parents':
        t=T.parse(a['tree'])
        arms={}
        for arm in ('P','W'):
            items=[]
            for h in range(start,stop):
                y=F.roll(b,s,dict(c,world=h),arm);w=y['world']
                assert w['night'][c['at']]==a[arm]['submission']['public']
                assert nd.path(w['search_log'][0],w)==commitment(a[arm])
                hp,j=F.outcome(t,w['tape'][c['at']:],h)
                items.append(dict(h=h,hp=hp,index=j,receipt=y))
            arms[arm]=items
        return publish(here,job,arms)
    if phase=='derive':
        z=L.query(b,s,dict(c,oracle=True,backwards=True,limit=360000))
        tree=z.pop('enumeration');pub=z['submission']['public']
        L.public_check(pub,s['pub'],c)
        assert not any(tree['fail'])
        v=dict(visible=pub,work=tree['steps'],menu_count=len(tree['menus']),expansion=sig(tree),expect=U.value(tree))
        return publish(here,job,v)
    if phase=='trace':
        v=read(DL/'sixderive/parts'/entry['path'])['rows'];rows=[]
        for h in range(start,stop):
            moves,hp=v['expect'][h];y=F.replay(b,s,dict(c,world=h),moves)
            assert y['end']==(hp or None)
            rows.append(y)
        return publish(here,job,rows)
    assert phase=='execute'
    f=DL/'backsix/policy'/entry['path'];policy=read(f);logs=[]
    for h in range(start,stop):
        g=dict(c,world=h);line,events=U.compile_prefix(b,s,g,policy)
        logs.append(dict(line=line,events=events,raw=F.roll(b,s,g,'P',line)))
    return publish(here,job,dict(logs=logs,frozen=fh(f)))
def run(phase,workers):
    meta=DL/'six/catalog.json'
    items=sorted([z for z in read(meta)if not any(z['unresolved'])],key=lambda v:v['i'])
    manifest=dict(items=items,root=fh(meta),code=fh(Path(__file__)),tag='six')
    run=DL/'backsix'
    if phase!='parents':
        assert (DL/'stage6/space.json').is_file()
        manifest.update(gate=fh(DL/'stage6/space.json'),space='stage6')
    if phase=='execute':
        manifest.update(frozen={x['path']:fh(run/'policy'/x['path'])for x in items})
    dst=spec('six'+phase,'e4',manifest)
    unit=720 if phase=='derive'else 24
    jobs=[(x['path'][:-3]+(f'-{i}'if unit!=720 else ''),x,i,i+unit,phase)for i in range(0,720,unit)for x in items]
    launch(dst,work,jobs,int(workers),begin,reserve=9e9)
    if phase=='derive':return
    groups=read(dst/'done.json')['files']
    main=spec('played6'if phase=='parents'else 'backsix','e4',{k:v for k,v in manifest.items()if k!='frozen'})
    idx={}
    for i,x in enumerate(items):
        seq=[]
        for key,y,start,stop,ph in jobs:
            if y!=x:continue
            f=dst/'parts'/(key+'.gz')
            assert fh(f)==groups[key];seq.append(read(f)['rows'])
        name=x['path'];m=additional()[x['i']]['row']['world_key']
        if phase=='parents':
            obj=dict(case=x,arms={arm:[v for a in seq for v in a[arm]]for arm in ('P','W')})
            entry=dict(file=name,digest=emit(main/'actual'/name,obj,3))
        elif phase=='trace':
            f=DL/'sixderive/parts'/name;assert fh(f)==read(DL/'sixderive/done.json')['files'][name[:-3]]
            policy=read(f)['rows'];policy['trace']=[y for a in seq for y in a];rules={}
            for (_,hp),tr in zip(policy['expect'],policy['trace'],strict=True):
                seen=[]
                for row in tr['rows']:
                    assert rules.setdefault(U.hist(seen,row[2]),row[0])==row[0]
                    seen.append(row)
                if not hp:assert rules.setdefault(U.hist(seen,tr['board']),None)is None
            emit(main/'policy'/name,dict(policy,rules=rules),3)
            continue
        else:
            h=fh(main/'policy'/name)
            assert all(a['frozen']==h for a in seq)
            obj=dict(frozen=h,actual=[y for a in seq for y in a['logs']])
            entry=dict(name=name,policy=h,receipt=emit(main/'actual'/name,obj,3))
        assert m not in idx
        publish(main,(m,x,phase),[[i,entry]])
        idx[m]=fh(main/'parts'/(m+'.gz'))
    if idx:emit(main/'done.json',dict(start=fh(main/'start.json'),files=idx,parts=fh(dst/'done.json')))
if __name__=='__main__':run(*sys.argv[1:])
