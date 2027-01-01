"""Plan-only continuations. Independent of training heads and evidence streams."""
from lab12 import *
import source11 as src
def prepare():
    jobs=[]
    for p in sorted((W/'natural/dev').glob('*.gz')):
        v=read(p)
        for x in v['records']:
            at=x['start']-1
            if v['full']['trail'][at]['m'][v['tape'][at]]!='EndTurn':continue
            jobs.append(dict(id=v['id'],prefix=v['tape'][:at],words=[[v['tape'][at]]],root=sig(x['c']),donor=v['donor']))
    jobs=sorted({x['root']:x for x in jobs}.values(),key=lambda x:sig([12031,x['root']]))
    for i,r in enumerate(jobs[:56]):r.update(cols=40 if i<15 else 12)
    save(W/'tasks/variance.json',jobs[:56])
def run(label,stream,part='0',stride='1',limit='0'):
    guard()
    idx=read(old.H/'index.json')
    batch=read(W/f'tasks/{label}.json')
    assert len({r['root']for r in batch})==len(batch)
    ready=[]
    for i,r in enumerate(batch[:int(limit) or None]):
        dst=W/f"trials/{label}/{r['root']}.gz"
        if dst.exists() or i%int(stride)!=int(part):continue
        case=idx[r['id']]
        assert case['split']=={'variance':'dev','fixed':'fixed','dense':'fixed','shift':'train','opportunity':'dev'}[label]
        ready.append((i,r,src.entry(case),dst))
    if not ready:return
    a=time.monotonic();tot=Counter()
    with closing(src.n.start())as host:
        built=time.monotonic()-a
        for i,r,b,dst in ready:
            guard(False)
            rows=[]
            for w in range(r['cols']):
                key=1210000000000000+int(stream)*10**11+i*100003+w
                for act in list(range(len(r['words'])))[::1-2*(w%2)]:
                    pref=r['prefix']+r['words'][act]
                    v=host.run(b,src.j.cfg('Plan'),dict(audit_force=pref,resalt_at=len(r['prefix']),resalt_key=key))
                    x=v['world']
                    assert x['tape'][:len(pref)]==pref and (not x['search_log']or x['search_log'][0]['step']==len(pref))
                    s=x['settled'][0]
                    rows.append(dict(a=act,u=w,key=key,hp=s['hp'],win=s['win'],tape=x['tape'],s=v['wall']))
                    tot.update(seconds=v['wall'],tickets=1)
            save(dst,dict(r=r,rows=rows))
            tot.update(roots=1,bytes=dst.stat().st_size)
            if tot['roots']%4==1:print(label,i,tot,round(time.monotonic()-a,3),flush=True)
        assert not host.identity()['denied']
    save(W/f'cost/{label}_{time.time_ns()}.json',dict(init=built,seconds=time.monotonic()-a,total=tot))
def fan(label,stream,n):
    guard()
    from contextlib import ExitStack
    with ExitStack()as ctx:
        ps=[]
        for i in range(int(n)):
            dst=W/f'cost/{label}_{i}_{time.time_ns()}.log'
            log=ctx.enter_context(dst.open('xb'))
            ps.append(subprocess.Popen([sys.executable,'-B','-u',__file__,'run',label,stream,str(i),n],stdout=log,stderr=-2))
        print([p.pid for p in ps],flush=True)
        codes=[p.wait()for p in ps]
        assert not any(codes),codes
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
