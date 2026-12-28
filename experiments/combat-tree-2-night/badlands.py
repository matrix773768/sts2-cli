"""Finite-life native crossover. Does not expose external conditions to search."""
from target2 import *
from crosshard import tested,gate,observe,env,fresh,traceback,exc,EL
from registry import tags,ROOMS
from contextlib import closing
def land(leaf=0,energy=36000,d=6,w=3,g=9,mode=10):
    return search(w=leaf*100+w,d=d,group=g,mode=mode,cost=energy)
def subjects():
    return EL+'0_7 1_7 2_5 6_8 7_8 12_6 13_7 14_8 17_5 18_8 30_6'.split()
def public_arms():
    return {f'Q{leaf}':land(leaf)for leaf in [0,1,2]}
def encounter(h,pr,u,tag,r,arm,cfg,entry=gate):
    k=r['key'];v=dict(key=k,arm=arm,build=tag,cfg=asdict(cfg),ok=False,report=[])
    def choose(h,hand,s,side,limit):
        run=quote2(h,hand,cfg,32,s)
        d=decode(run)
        assert not d['sampled'] and d['word']>=0
        assert len(run['F'])==d['m']
        v['report'].append({a:run[a]for a in ('V','M','I','L','N')})
        return run
    cpu0=sum(cpu(p)for p in [pr.p,h,u.p]);t=now()
    try:tested(r,pr,h,u,arm,cfg.fuel,v,choose,entry)
    except (KeyError,IndexError,BrokenPipeError,ValueError,TypeError,OverflowError,AssertionError,AttributeError,RuntimeError,ZeroDivisionError) as e:
        v.update(error=exc(e),trace=traceback.format_exc()[-1450:])
    v['whole']=now()-t
    if all(p.poll()is None for p in [pr.p,h,u.p]):v['cpu']=sum(cpu(p)for p in [pr.p,h,u.p])-cpu0
    return v
def suite(grid,tag,folder,keys,n=1,fam=None,entry=gate):
    w=env()
    from life8 import Life
    cohort=fresh()if fam is None else fam
    keys=list(keys)
    keep(folder+'/lock.json',dict(arms={a:asdict(c)for a,c in grid.items()},tag=tag,keys=keys,
         engine=pin(executable(tag)),service=pin(OUT/tag/'service.exe'),entry=entry.__name__,
         public=[cohort[k]['public']for k in keys]))
    def thread(slot):
        for j in range(slot,len(keys),n):
            k=keys[j]
            order=list(grid)
            at=j%len(order)
            for a in order[at:]+order[:at]:
                p=f'{folder}/{k}-{a}.gz'
                if (OUT/p).exists():continue
                guard()
                with service(tag)as h,observe(tag)as u,closing(Life())as pr:
                    if getattr(entry,'online',False):
                        from landing import recent
                        u.filter_step=recent
                    if tag=='v15':
                        from landing import step
                        u.filter_step=step
                    z=encounter(h,pr,u,tag,cohort[k],a,grid[a],entry)
                    z['online_filter']=getattr(u,'hits',0)
                    save(p,z)
                    print(k,a,len(z.get('steps',[])),z.get('won'),z.get('paid'),int(z['whole']/1e6),z.get('error',''),flush=True)
    # Each observer initialization rebuilds the inherited card registry.
    # Never interleave two registries in the same process.
    for slot in range(n):thread(slot)
def test():
    suite({'q':land(0,12000),'r':land(2,12000)},'v12','shore',EL+'30_6 17_5 13_7 12_6 18_8 7_8'.split())
def pilot():suite(public_arms(),'v13','steady',subjects(),1)
def read(folder='badlands'):
    info=get(folder+'/lock.json');bad=[]
    for k in info['keys']:
        text=[]
        for a in info['arms']:
            f=OUT/f'{folder}/{k}-{a}.gz'
            if not f.exists():text.append('NA');continue
            r=get(f)
            if not r['ok']:bad.append((a,k,r.get('trace','')[-500:]));text.append('bad')
            else:text.append(str(r['paid'])if r['won']else '-'+str(r['paid']))
        print(k,*text)
    if bad:print(len(bad),bad[:2])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
