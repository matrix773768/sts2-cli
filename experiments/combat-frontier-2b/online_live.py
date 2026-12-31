"""Actual OP4 worlds. No rollout state or seed goes to the planner."""
from online import *
LIVE=Z/'physical'
NAMES={'V4':V,'H1':H}
class Actor(duo.Script):
    def __init__(self,a):
        self.exe=Z/'online.exe';self.modes=list(NAMES)
        self.p=subprocess.Popen([self.exe,'ask','8',str(a),'1.1','0','13','0',','.join(NAMES.values())],stdin=-1,stdout=-1)
        self.costs=lru_cache(None)(self.call)
    def close(self):
        self.costs.cache_clear()
        super().close()
def file(a,k):return LIVE/f'play-{a}-{k}.gz'
def physical(n):
    plan=verify()
    LIVE.mkdir(exist_ok=True)
    with closing(duo.op.Lab())as lab:
        for a in BATCH[:n]:
            if now()>HAND:return
            with closing(Actor(a))as actor:
                for k in range(6):
                    target=file(a,k)
                    if target.with_suffix('.ok').exists():
                        assert digest(target)==read(target.with_suffix('.ok'))['sha']
                        continue
                    t=time.perf_counter();data=[]
                    for master,world in sl.cases(plan['seeds'],k,a):
                        safe(False);pair={}
                        for m in NAMES:
                            frames=duo.physical(lab,19,a,world,actor,m)
                            tape=[x['index']for x in frames[1:]]
                            c=collections.Counter()
                            g,pay,history=op.replay(world,frames,c)
                            assert c['death']+c['win']==1
                            win=c['win'];life=frames[-1]['settled']if win else 0
                            assert life==(70-pay)*win and (win or pay==64)
                            pair[m]=dict(root=op.rid(g),tape=tape,history=op.sha(op.raw(history)),hp=life,win=win,
                                loss=pay,segments=len(history),start=op.sha(op.raw(frames[0])),end=op.sha(op.raw(frames[-1])))
                        data.append([master,world,pair])
                        assert peak(actor.p)<5.5e9
                    pack(target,data,t)
                    print(a,k,round(time.perf_counter()-t,1),peak(actor.p),flush=True)
def check(n):
    plan=verify();results=[]
    with closing(duo.op.Lab())as lab:
        for a in BATCH[:n]:
            safe()
            with closing(Actor(a))as actor:
                for k in range(6):
                    target=file(a,k)
                    assert digest(target)==read(target.with_suffix('.ok'))['sha']
                    assert read(path('pass',k,a).with_suffix('.ok'))['sha']==digest(path('pass',k,a))
                    for (master,world,entry),(s,n0,r),(s1,n1)in zip(unpack(target),unpack(path('pass',k,a)),sl.cases(plan['seeds'],k,a),strict=True):
                        assert s1==master==s and n1==world==n0==op.seed(s,19,a)
                        rec=dict(a=a,s=s,n=n0)
                        for m in ('P','T','D21','A21'):
                            for name in ('hp','win','segments','loss'):rec[m+'_'+name]=r[m+'_'+name]
                        for m in NAMES:
                            hit=entry[m];frames=lab(seed=world,init=True,actions=hit['tape'])
                            assert [x['index']for x in frames[1:]]==hit['tape']
                            c=collections.Counter()
                            g,pay,events=op.replay(world,frames,c)
                            assert op.rid(g)==hit['root']==r['root']and c['win']==hit['win']and pay==hit['loss']
                            assert (frames[-1]['settled']if c['win']else 0)==hit['hp']==(70-pay)*c['win']
                            for key,obj in [('history',events),('start',frames[0]),('end',frames[-1])]:
                                assert hit[key]==op.sha(op.raw(obj))
                            z=0
                            for off,st,word,fee in events:
                                pred=actor.costs(vector(z,st))[m]
                                assert pred[:2]==(word,fee)
                                z+=int(word[-1]=='E')
                            assert len(events)==hit['segments']
                            for name in ('hp','win','segments','loss'):rec[m+'_'+name]=hit[name]
                        results.append(rec)
                        assert peak(actor.p)<5.5e9
                print('checked',a,len(results),flush=True)
    return results
def report(n):
    table=check(n)
    save(LIVE/f'checked-{n}.csv',table)
    seeds=sorted(validate()['seeds']);lookup={(u['a'],u['s']):u for u in table}
    assert len(lookup)==len(table)==n*360
    w=np.random.default_rng(726311).multinomial(360,np.ones(360)/360,B)/360
    w=np.vstack((np.ones(360)/360,w))
    total=[];cells=[];exceptions=[]
    for group,grid in [('extra',COHORT),('dev',CELLS),('all',BATCH)]:
        if not set(grid)<=set(BATCH[:n]):continue
        for m,b in [('V4','T'),('V4','D21'),('V4','H1'),('V4','P'),('V4','A21'),('H1','D21'),('H1','T'),('D21','T')]:
            def matrix(f):return np.array([[lookup[a,s][f]for s in seeds]for a in grid],dtype=float)
            x=matrix(m+'_hp')-matrix(b+'_hp');net=matrix(m+'_win')-matrix(b+'_win')
            r=dict(group=group,m=m,b=b,n=x.size,wins=int(matrix(m+'_win').sum()),hp=matrix(m+'_hp').mean(),
                saved=int((net>0).sum()),lost=int((net<0).sum()),net=int(net.sum()),best=x.max(),worst=x.min(),
                positive=int((x>0).sum()),negative=int((x<0).sum()),gain=x[x>0].sum(),loss=-x[x<0].sum())
            ci(r,'change',w@x.mean(axis=0));ci(r,'rate',w@net.mean(axis=0))
            total.append(r)
            for sign,category in [(1,'best'),(-1,'worst')]:
                i,j=np.unravel_index(np.argmax(sign*x),x.shape)
                exceptions.append(dict(group=group,m=m,b=b,case=category,a=grid[i],master=seeds[j],
                    delta=x[i,j],net=net[i,j],loss=lookup[grid[i],seeds[j]][m+'_loss'],prior=lookup[grid[i],seeds[j]][b+'_loss']))
            if group!='all':
                for a,v,u in zip(grid,x,net,strict=True):
                    item=dict(group=group,a=a,m=m,b=b,n=360,saved=int((u>0).sum()),lost=int((u<0).sum()),net=int(u.sum()),best=v.max(),worst=v.min())
                    ci(item,'change',w@v);cells.append(item)
    for name,d in [('TOTAL',total),('CELLS',cells),('EXTREMES',exceptions)]:
        if d:save(DOC/(f'REPLAN-LIVE-{n}-'+name+'.csv'),d)
    for u in total:
        if u['m']=='V4':print(u['group'],u['m'],u['b'],*[round(u[k],4)for k in ('change','change_lo','change_hi','saved','lost','worst')])
if __name__=='__main__':
    if sys.argv[1]=='run':physical(int(sys.argv[2]))
    else:report(int(sys.argv[2]))
