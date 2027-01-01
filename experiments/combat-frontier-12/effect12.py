"""Disaggregate the representation tests. No evaluation output can select a checkpoint."""
from measures12 import *
def run():
    def src(part):
        root=W/f'inputs/{part}_dev'
        return read(root/'keys.gz'),{p.stem:np.load(p,mmap_mode='r')for p in root.glob('*.npy')}
    vk,v=src('value');ak,d=src('ability')
    q=d['q'];y=d['f']
    training=read(W/'review/training.json')
    source=np.array([k[1]for k in vk])
    who=np.array([k[2]for k in vk])
    qwho=np.array([k[2]for k in ak])
    groups=defaultdict(list)
    for i,r in enumerate(vk):
        if not r[6]:groups[r[1],r[3],r[5]].append(i)
    pairs=np.array([[i[0],j]for i in groups.values()for j in i[1:]])
    full=read(W/'stat/fixed.gz')['scores']
    out={};raw={};store=defaultdict(list)
    for t in training:
        tag=t['run'];g=t['arm'];config=read(W/f'models/{tag}/run.json')
        o=read(W/f'review/outputs/{tag}.gz')
        means=np.array(o['mu'])[np.arange(len(vk)),(source=='T').astype(int)]
        err=80*(means-v['y'])
        dp=err[pairs[:,0]]-err[pairs[:,1]]
        qs=np.array(o['f'])[:,:,0]
        eb=(qs-y[:,:,0])**2
        use=y[:,:,3]
        valid=use.sum(1)>0
        z=np.average(eb[valid],weights=use[valid],axis=1)
        common=full.get(tag,full.get(g))
        assert common
        metrics=dict(source={k:stats(abs(err[source==k]))for k in sorted(set(source))},
             gaps={k:stats(abs(dp[source[pairs[:,0]]==k]))for k in ['G','T']},
             common={k:common[k]for k in ['first','base','shared','C1','common']},hp=interval(abs(err[source!='T']),who[source!='T']),
             brier=None if g=='K0'else interval(z,qwho[valid]),exposure=config['exposure'],chosen=t['selected'],wall=t['train'],pre=config['cfg']['pre'],
             pre_seconds=sum(max([r['elapsed']for r in config['curve']if r['phase']==p],default=0) for p in [0]),
             forward_seconds=t['time'],hp_plan=t['plan'],stage=None if g=='noZ'else t['stage'])
        out[tag]=metrics
        if g in ['K0','KA','KB']and t['dose']=='full':
            store[g].append(dict(z=z,err=abs(err),pair=abs(dp)))
    effects={}
    for a,b in [('KB','KA'),('KB','K0'),('KA','K0')]:
        delta=lambda k:np.mean([u[k]-w[k]for u,w in zip(store[a],store[b])],0)
        effects[a+'-'+b]=dict(absolute=interval(delta('err')[source!='T'],who[source!='T']),
           pairs=interval(delta('pair'),who[pairs[:,0]]),brier=interval(delta('z'),qwho[valid])if b!='K0'else None)
    print(effects)
    save(W/'stat/learning.json',dict(runs=out,effects=effects))
if __name__=='__main__':run()
