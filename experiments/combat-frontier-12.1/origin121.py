"""Physical source, independent draw-law and common-horizon reader."""
from reader121 import *
from fractions import Fraction
def chances(c):
    cards=[z for z,m in c['bag']for _ in range(m)]
    start=c['top'][:1]or cards or c['bottom'][:1]or c['discard']
    return {k:Fraction(n,len(start))for k,n in Counter(map(sig,start)).items()}
def compare(a,b):
    return sorted((v['kind'],v['level'])for v in a)==sorted((v['kind'],v['level'])for v in b)
def source(pr,r):
    start=len(r['prefix']);obs=[];phases=[]
    for word in r['actions']:
        raw=pr(r['id'],r['prefix']+word,trace=True,fork=[start,r['screen']])
        step=raw['trail'][-1];assert step['m'][word[-1]]=='EndTurn'
        assert sig(raw['trail'][start]['b'])==r['root']
        entry=step['b'];cut=step['cuts'][0][0];d=raw['nodes'][0]['b']
        hp=gross(sum([flatten_frame(z)for z in raw['trail'][start:]],[]))[0]
        obs.append([entry,cut,d,hp]);phases.append([sig(entry),sig(cut),sig(d),hp])
    (a,c,u,p),(b,d,v,q)=obs
    typ=r['source'];assert a!=b
    def actor(x):return [[e[k]for k in ('kind','hp','block','powers')]for e in x['enemies']]
    witness=[]
    if typ=='inventory':
        assert actor(a)==actor(b) and p==q
        assert a['powers']!=b['powers']or a['bag']!=b['bag']or not compare(a['hand']+a['discard'],b['hand']+b['discard'])or any(a[k]!=b[k]for k in ('exhaust','top','bottom'))
    elif typ=='demand':
        assert p!=q and r['mechanisms']['checkpoint'][0]!=r['mechanisms']['checkpoint'][1]
        t=r['target_index']
        assert u['enemies'][t]['hp']!=v['enemies'][t]['hp']
    elif typ=='target':
        assert sum(map(alive,a['enemies']))>=2 and actor(c)!=actor(d)or any(dict(c['powers']).get(s,0)!=dict(d['powers']).get(s,0)for s in ('Strength','DemonForm'))
    else:
        assert typ=='draw'
        left=chances(c);right=chances(d)
        assert left and right and left!=right
        assert a['bag']!=b['bag']or a['top']!=b['top']or len(c['discard'])>len(u['discard'])or len(d['discard'])>len(v['discard'])
        witness=[[k,str(left.get(k,0)),str(right.get(k,0))]for k in sorted(set(left)|set(right))if left.get(k)!=right.get(k)]
    return [r['root'],typ,r['task'],phases,witness]
def run():
    guard();allgroups={};test={}
    with closing(Probe('pr4'))as pr:
        for g in ('train','dev'):
            rows0=read(W/f'rosters/{g}.gz')
            allgroups[g]=[source(pr,r)for r in rows0]
            print(g,Counter(x[1]for x in allgroups[g]),flush=True)
    base=V/'tensors/dev/time'
    qs=read(base/'queries.gz');goals=np.load(base/'y.npy')
    for seed in (120,121,122):
        arms=[read(V/f'learn/{a}{seed}_240.gz')['time']for a in ('N','M')]
        joint=[]
        for i,qu in enumerate(qs):
            at={q['window']:j for j,q in enumerate(qu)if q['op']=='joint'and q['subject']=='Strength'}
            if set(at)!={1,2}:continue
            joint.append([[goals[i,j,0],*[m[i][j][0]for m in arms]]for j in (at[1],at[2])])
        z=np.array(joint)
        test[seed]=dict(n=len(z),positive=z[:,:,0].sum(0),brier=((z[:,:,1:]-z[:,:,:1])**2).mean(0))
        print(seed,test[seed],flush=True)
    save(V/'audit/origin.gz',dict(sources=allgroups,joint=test))
if __name__=='__main__':run()
