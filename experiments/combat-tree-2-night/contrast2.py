"""Development only. Independent fresh conditions, same initial prefix test and receding-horizon combat."""
from stridef import *
from clust2 import boot
EV='case tick state j m path length paid price abort proposed size quote mass endpoint order next cursor elapsed owner'.split()
def candidates():
    a=nominees()
    return {'Shallow':replace(a['single'],depth=1),'Deep':a['single'],'NoPlus':replace(a['single'],mode=6),
            'Mix':a['orig'],'Mix1':replace(a['orig'],depth=1),'Guide':a['aim'],'Cycle':a['cycle'],'Step':a['step'],
            'Small':replace(a['single'],fuel=24000),'Long':replace(a['single'],fuel=260000),'Base':handle('D1')}
def letter(h,r,root,tail,mode,salts,slot=0,dump=None):
    n=len(salts)
    z=send(h,'follow',r,*root.vec(),*tail.vec(),mode,slot,n,n if dump is None else dump,*salts)
    assert len(z['B'])==n and all(s==t[0]and t[2]for s,t in enumerate(z['B']))
    traces=defaultdict(list)
    for t in z['E']:
        d=dict(zip(EV,t,strict=True));traces[d['case']].append(d)
    for key,v in traces.items():
        assert len(v)==z['B'][key][-1] and sum(d['paid']for d in v)==z['B'][key][1]
        assert all(t['next']==u['state']for t,u in zip(v,v[1:]))
        assert v[0]['path']==z['A'][0][2]
    return z
def validate():
    with service('v14')as h:
        for r in rootset(['30210','4658','27010','17986','32746','163']):
            x=r['rank'];cfg=candidates()['Deep']
            z=quote2(h,r,cfg);orig=get('stride/'+x+'-single.gz')
            assert z['F']==orig['F'] and z['M']==orig['M']
            tapes=[get(f'range1/{x}-{j}.gz')for j in range(3)]
            w=letter(h,r,cfg,cfg,0,[q['salt']for q in tapes],dump=4)
            for j,q in enumerate(tapes):
                a=q['runs']['single']
                assert [a['paid'],a['won'],a['last']]==w['B'][j][1:4]
                assert [t[5:8]for t in w['E'] if t[0]==j]==[t[3:6]for t in a['steps']]
            v=letter(h,r,cfg,cfg,3,[q['salt']for q in tapes])
            print(x,[a[1]for a in w['B']],[a[1]for a in v['B']],round(w['ns']/1e6),flush=True)
def pick():
    return {x:s.split()for x,s in [
        ('30210','Base Shallow Deep Mix Guide Long'),
        ('4658','Base Shallow Deep Mix NoPlus Cycle'),
        ('21450','Base Deep Small Mix'),
        ('27010','Base Deep Mix Step'),
        ('3714','Base Shallow Deep NoPlus Mix'),
        ('22074','Base Deep Mix Mix1 Guide'),
        ('21138','Deep Small Mix'),
        ('16578','Deep Small Mix'),
        ('17986','Base Deep Mix'),
        ('32746','Base Deep Mix Guide'),
        ('163','Base Shallow Deep Mix Guide'),
        ('32122','Base Shallow Deep NoPlus Mix'),
        ('32210','Base Shallow Deep Mix'),
        ('30466','Base Shallow Deep Cycle'),
        ('20170','Deep Mix Step'),
        ('28426','Base Shallow Deep Mix')]}
def cases(total='128',tag='v14',src='contrasts'):
    total=int(total)
    grid=candidates();tail=grid['Deep']
    roles=pick()
    spec=dict(total=total,chunk=16,tag=tag,type='development-only targeted',roles=roles,
         grid={a:asdict(c)for a,c in grid.items()},exe=pin(executable(tag)),stream='realized-hold-2',tail='Deep')
    keep(src+'/spec.json',spec)
    for k in ('labels','quotes','schedule'):
        (OUT/src/k).mkdir(parents=True,exist_ok=True)
    data={r['rank']:r for r in rootset(roles)}
    def work(i,j,x):
        r=data[x]
        keys=roles[x]
        with service(tag)as h:
            # No re-use of any root result in label data. Compute the
            # public menus and the actual committed first prefixes again.
            tasks={}
            for a in keys:
                f=f'{src}/quotes/{x}-{a}.gz'
                c=grid[a]
                if not(OUT/f).exists():
                    v=quote2(h,r,c,33)
                    prev=None;hits=[]
                    for t,u in enumerate(v['U']):
                        if not prev or prev[6]!=u[6]or u[0]==0 or len(prev)!=len(u):hits.append((t,u))
                        prev=u
                    v['track']=hits
                    v['entries']=len(v.pop('U'))
                    save(f,v)
                else:v=get(f)
                d=decode(v)
                assert d['auto']==1 or d['m']==1
                for method in ['G1','Common','Live']:
                    t=dict(mode=int(method=='G1')*3,tail=a if method=='Live'else 'Deep',count=total)
                    if method=='Live':which=(a,'Live')
                    elif method=='Common'and a=='Deep':which=(a,'Live')
                    else:which=(d['word'],d['length'],method)
                    jobs=tasks.setdefault(which,dict(a=a,side=method,config=t,labels=[]))
                    jobs['labels'].append([a,method])
                if x=='30210'and a in ('Deep','Mix','Base'):
                    tasks[a,'plan']=dict(a=a,side='Script',labels=[[a,'Script']],config=dict(tail='Deep',mode=1,count=total))
                if a in ('Mix','Deep'):
                    tasks[a,'keep']=dict(a=a,side='Policy',labels=[[a,'Policy']],config=dict(tail=a,mode=2,count=total))
            keep(f'{src}/schedule/{x}.json',list(tasks.values()))
            for job in tasks.values():
                a=job['a'];m=job['config'];side=job['side']
                for it in range(0,total,16):
                    path=f'{src}/labels/{x}-{a}-{side}-{it}.gz'
                    if (OUT/path).exists():continue
                    guard()
                    salts=[number(spec['stream'],r['key'],u)for u in range(it,min(total,it+16))]
                    v=letter(h,r,grid[a],grid[m['tail']],m['mode'],salts,dump=len(salts)+1 if it==0 else None)
                    v['conditions']=salts
                    save(path,v)
                print(x,a,side,flush=True)
    # Dynamic scheduling starts expensive, varied roots first.
    parallel(enumerate(roles),6,work)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
