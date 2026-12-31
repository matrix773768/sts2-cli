"""Separate actual tapes. No deck, seed, or PL gain is used as an input to ranking."""
import online_live as phys
from staged_test import *
LIVE=S/'physical'
NAMES={'N32':'N32','P32':'P32'}
class StageActor(duo.Script):
    def __init__(self,a):
        self.exe=S/'stage.exe';self.modes=list(NAMES)
        self.p=subprocess.Popen([self.exe,'ask','8',str(a),'1.1','0','13','0',','.join(NAMES.values())],stdin=-1,stdout=-1)
        self.costs=lru_cache(None)(self.call)
    def close(self):
        self.costs.cache_clear()
        super().close()
def replay(lane,total):
    plan=check_stage()
    assert read(DOC/'LOCK-STAGED-LIVE.json')['plan']['names']==NAMES
    chosen=BATCH[lane::total]
    env=dict(vars(phys),LIVE=LIVE,Actor=StageActor,NAMES=NAMES,BATCH=chosen,verify=check_stage)
    for f in [phys.file,phys.physical,phys.check]:env[f.__name__]=types.FunctionType(f.__code__,env)
    env['physical'](len(chosen))
    if now()>=HAND:return
    raw=env['check'](len(chosen))
    assert len(raw)==360*len(chosen)
    save(LIVE/f'checked-{lane}-{total}.csv',raw)
def summarize(total):
    seeds=sorted(check_stage()['seeds'])
    w=np.random.default_rng(726311).multinomial(360,np.ones(360)/360,phys.B)/360
    w=np.vstack((np.ones(360)/360,w))
    tab=[{k:int(v)for k,v in r.items()}for j in range(total)for r in rows(LIVE/f'checked-{j}-{total}.csv')]
    lookup={(r['a'],r['s']):r for r in tab}
    assert len(tab)==len(lookup)==7560
    for u in rows(phys.LIVE/'checked-21.csv'):
        v=lookup[int(u['a']),int(u['s'])]
        assert all(int(u[k])==v[k]for k in v if k in u)
        for k in ['H1_hp','H1_win','V4_hp','V4_win']:v[k]=int(u[k])
    stats=[];cells=[];specials=[]
    for name,grid in [('other',OTHER),('pilot',PILOT),('all',BATCH)]:
        def matrix(k):return np.array([[lookup[a,s][k]for s in seeds]for a in grid],dtype=float)
        for m,base in [('N32','A21'),('P32','A21'),('N32','P32'),('N32','D21'),('P32','D21'),('N32','T'),('P32','T'),('N32','H1')]:
            hp=matrix(m+'_hp');x=hp-matrix(base+'_hp');net=matrix(m+'_win')-matrix(base+'_win')
            row=dict(grid=name,m=m,base=base,hp=hp.mean(),n=x.size,wins=int(matrix(m+'_win').sum()),
                     saved=int((net>0).sum()),lost=int((net<0).sum()),net=int(net.sum()),
                     positive=int((x>0).sum()),negative=int((x<0).sum()),best=x.max(),worst=x.min())
            phys.ci(row,'change',w@x.mean(axis=0));phys.ci(row,'rate',w@net.mean(axis=0));stats.append(row)
            if name!='all':continue
            for a,v,d in zip(grid,x,net,strict=True):
                cell=dict(a=a,m=m,base=base,net=int(d.sum()),positive=int((v>0).sum()),negative=int((v<0).sum()),best=v.max(),worst=v.min())
                phys.ci(cell,'change',w@v);cells.append(cell)
            for k in [np.argmax(x),np.argmin(x),*np.flatnonzero(net)]:
                i,j=np.unravel_index(k,x.shape)
                specials.append(dict(a=grid[i],master=seeds[j],m=m,base=base,hp=x[i,j],net=net[i,j]))
    for k,v in [('TOTAL',stats),('CELLS',cells),('CASES',specials)]:save(DOC/f'STAGED-LIVE-{k}.csv',v)
    print([(v['m'],v['base'],v['change'],v['net'])for v in stats[-8:]])
if __name__=='__main__':
    if sys.argv[1]=='lock':
        stamp('LOCK-STAGED-LIVE',dict(names=NAMES,targets='N32 vs A21, supplementary',grid=BATCH,columns=360),
            [DOC/'LOCK-STAGED.json',S/'stage.exe',DOC/'STAGED.md',P/'duolive.py'])
    if sys.argv[1]=='play':replay(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':summarize(int(sys.argv[2]))
