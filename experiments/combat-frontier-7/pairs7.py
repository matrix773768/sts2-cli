"""Precommit candidate pairs based on encountered public menus and internal nomination only.
A distinct ticket family prices them after the choice was recorded."""
from hub7 import *
def pick(z):
    r=z['case'];name=r['id']
    w=z['result']['world'];options=[]
    for l in w['search_log']:
        j=l['step'];s=l['f6'];a=s.get('result7')
        if not a or len(a['steps'])!=2 or a.get('reason'):continue
        words=s['offer']['words'];tags=s['offer']['kinds']
        start,final=a['initial'],a['pick']
        raw,after=a['steps'];cp=raw['values'];v=a['values']
        assert all(cp[i]is not None for i in [start,final])
        if final!=start:
            i,k=start,final
        else:
            i=start
            pool=[h for h,p in enumerate(v)if h!=i and p is not None and cp[h]is not None]
            if not pool:continue
            k=max(pool,key=lambda h:v[h])
        if v[i]is None or v[k]is None:continue
        ids=[i,k]
        if abs(cp[i]-cp[k])<1e-4 and abs(v[i]-v[k])<1e-4:continue
        flipped=(i==final)
        if int(sig(['reverse7',name,j])[-1],16)%2:ids.reverse()
        r1=dict(id=name,j=j,cell=r['cell'],turn=l['turn'],prefix=w['tape'][:j],
            words=[words[o]for o in ids],tags=[tags[o]for o in ids],samefirst=words[i][0]==words[k][0],
            C=[cp[o]for o in ids],push=[v[o]for o in ids],change=not flipped,
            incumbent=ids.index(start),select=ids.index(final),partial=any(words[o]not in [t['actions']for t in l['options']]for o in ids))
        options.append(r1)
    if not options:return []
    picks=[]
    def add(data,scope):
        if data:picks.append(dict(min(data,key=lambda x:sig([name,x['j'],scope])),scope=scope))
    add(options,'ordinary')
    add([x for x in options if x['change']and x['j']!=picks[0]['j']],'extra')
    return picks
def make(label,group,source='extend'):
    rows=[];files=[]
    for r,b in panel(group):
        p=W/source/'Push'/(r['id']+'.gz')
        z=get(p);assert z['case']==r and z['b']==b
        rows.extend(pick(z));files.append(digest(p))
    rows=sorted(rows,key=lambda u:sig([label,u['id'],u['j']]))
    assert len(set((u['id'],u['j'])for u in rows))==len(rows)
    for k,u in enumerate(rows):u['index']=k
    print(label,len(rows),Counter((r['scope'],r['change'])for r in rows),Counter(r['cell'] for r in rows))
    log(H/(label+'.json'),dict(rows=rows,source=source,group=group,files=files,clock=pulse('pool'+label,True)))
def ticket(i,t,family):
    assert i<10000 and t<10000 and 0<family<100
    return 800000000000000+family*2000000000000+i*110000000+t*7919
def load(label):
    pool=get(H/(label+'.json'))
    m={r['id']:(r,b)for r,b in panel(pool['group'])}
    return [(o,*m[o['id']])for o in pool['rows']]
def roll(e,b,o,t,mode,cfg):
    key=ticket(o['index'],t,cfg[1]);j=o['j']
    out=[];root=None
    for a in (range(2)if t%2==0 else [1,0]):
        prefix=o['prefix']+o['words'][a]
        offline=dict(audit_force=prefix,resalt_at=j,resalt_key=key)
        before=tick()
        x=e.run(b,cfg[0],offline);span=tick()-before
        w=x['world'];s=w['settled'][0]
        if root is None:root=w['depth']['root']
        assert w['depth']['root']==root and w['tape'][:len(prefix)]==prefix
        assert not w['search_log']or w['search_log'][0]['step']==len(prefix)
        assert s['win']==(s['hp']>0)
        out.append(dict(a=a,key=key,hp=s['hp'],win=s['win'],tape=w['tape'][j:],n=len(w['search_log']),
            charge=span,wall=x['wall'],policy_ns=x['policy_ns']))
    return sig(root),sorted(out,key=lambda q:q['a'])
def batch(name,binary,label,mode,family,n,part='0',parts='1',end='0',offset='0'):
    from play7 import launch,version
    guard(True)
    data=load(label)
    if int(end):data=data[:int(end)]
    rows=data[int(part)::int(parts)]
    job=name+'_'+str(part)
    pulse('paired'+job,True)
    cfg=(version(mode),int(family));ns=int(n)
    with closing(launch(binary))as e:
        print(name,len(rows),ns,'loaded',e.load*1e-9,flush=True)
        for o,r,b in rows:
            ts=tick();i=o['index'];values=[];root=None
            dest=W/name/f'{i:04}.gz';assert not dest.exists()
            for t in range(int(offset),int(offset)+ns):
                h,v=roll(e,b,o,t,mode,cfg)
                if not root:root=h
                assert h==root
                values.append(v)
            log(dest,dict(o=o,mode=mode,cfg=cfg,offset=int(offset),samples=values,root=root,elapsed=tick()-ts))
            pulse('pair'+job)
            print(i,r['id'],o['j'],round((tick()-ts)/1e9,3),flush=True)
        log(H/'jobs'/(job+'.json'),dict(label=label,indices=[r['index']for r,_,_ in rows],identity=e.identity(),clock=pulse('pairedend'+job)))
if __name__=='__main__':
    if sys.argv[1]=='make':make(*sys.argv[2:])
    else:batch(*sys.argv[1:])
