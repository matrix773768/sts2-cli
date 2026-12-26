from ctxs import *
CFG={'full':(0,0,50,0),'strict':(1,0,50,0),'J':(2,4,50,2),'H8':(3,8,50,2),'H':(3,4,50,2),
     'J3':(2,4,50,3),'J25':(2,4,25,2),'J75':(2,4,75,2),'Q4':(0,4,50,0)}
CFG.update({f'T{i}':(4,4,50,i)for i in range(4)})
PANEL=['P11','976065','P08','954464','P09','955071','P00','967891']
FIELDS='estimate path ns states menus picks edges hits menu_hits deals offered kept solo contested eligible tests bound_hits cuts affected rule_ns wide root_calls policy unresolved steps offline_ns played replan extra_states extra_edges extra_hits extra_cuts'.split()
DIGITS=[0,1,2,5,3,4,14,13,6]
def decode(word):return [DIGITS[int(j)]for j in str(int(word))]if int(word)else []
def msg(st,mask,cfg,cmd=1,t=16,hp=255):
    g,h,b,e,d=st
    return ' '.join(map(str,[cmd,*cfg,mask,t,hp,*g,*h,*b,e,d])).encode()
def ask(u,*args):
    data,*audit=u.ask(msg(*args)).split(b'#')
    vals,*menu=data.split(b'|')
    fs=FIELDS+(['eligible_ns']if len(vals.split())>len(FIELDS)else [])
    r={k:(float(v)if k in ['estimate','policy','unresolved','steps']else int(v))for k,v in zip(fs,vals.split(),strict=True)}
    r.update(menu={trial4.show(decode(k)):float(v)for k,v in (x.split()for x in menu)},cuts_sample=[list(map(int,r.split()))for r in audit])
    r['path']=trial4.show(decode(r['path']))
    return r
def inputs():
    return {v['name']:v for f in ['dev.gz','new.gz']if (Zs/f).exists()for v in read(Zs/f)}
def single(u,r,arm,profile=False):
    args=(r['st'],r['mask'],CFG[arm])
    start=clock2(u);a=ask(u,*args,0)
    n=min(128,max(1,round(65000000/max(1,a['ns']))))
    values=[a['ns']]
    for _ in range(n-1):
        x=ask(u,*args,0);values.append(x['ns'])
        assert a['estimate']==x['estimate']and a['path']==x['path']
    elapsed=cost2(start,clock2(u))
    c=clock2(u);z=ask(u,*args,3 if profile else 6)
    both=cost2(c,clock2(u))
    assert a['path']==z['path']and a['estimate']==z['estimate']
    u.clear()
    return dict(name=r['name'],public=r['public'],arm=arm,cfg=CFG[arm],cold=a,reps=values,time=elapsed,both=both,check=z)
def run(tag,group,arms,names):
    roots=inputs();u=Engines(tag)
    try:
        for i,name in enumerate(names):
            r=roots[name]
            j=i%len(arms)
            for k in arms[j:]+arms[:j]:
                f=f'{group}/{name}-{k}.gz'
                if (Zs/f).exists():continue
                gate();z=single(u,r,k,group in ('test','bound')and k in ('strict','full'))
                z['program']=tag
                a=z['cold'];v=z['check']
                print(name,k,a['path'],round(a['estimate'],7),round(v['policy'],7),v['unresolved'],a['states'],a['edges'],v['eligible'],a['cuts'],round(a['ns']/1e6,3),round(v['offline_ns']/1e6,3))
                puts(f,z)
                if v['unresolved']:print('UNRESOLVED',name,k,v['unresolved'])
    finally:u.close()
if __name__=='__main__':
    tag,group,arms,*ids=sys.argv[1:]
    run(tag,group,arms.split(','),PANEL if ids==['pilot']else list(inputs())if ids==['all']else ids)
