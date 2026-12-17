"""Coverage by root and opponent; exclusion is by technical status only."""
from base13 import *
def main():
    coverage=[]
    for n in [0,12,10,11]:
        pred=load(OUT/f'scores{n}.npz')['prediction']
        if n:
            obs=load(OUT/f'observed{n}.npz')['loss']
        else:
            obs=load(verified(12,'panel.npz'))['net'].swapaxes(1,2)
        meta=read(OUT/f'inputs{n}.json.gz')
        rejected={u['seed'] for i,u in enumerate(meta) if not np.isfinite(obs[i]).all()}
        assert rejected==(set() if n else {1841300213})
        for i,t in enumerate(meta):
            for e,enemy in enumerate(t['enemies']):
                a,b=np.isfinite(obs[i,e]).sum((1,2)).tolist()
                target=len(t['endpoints'])
                count=np.isfinite(pred[i,e,...,-target:]).sum((1,2))
                assert np.all(count==3*target)
                reason=('technical' if a+b<target*16 else 'same_world') if t['seed'] in rejected else 'eligible'
                coverage.append(dict(panel=n,seed=t['seed'],root=t['id'],enemy=enemy,act=t['act'],floor=t['floor'],
                     paths=target,fold_target=target*8,A=a,B=b,reason=reason,included=int(not t['seed'] in rejected),
                     **dict(zip(ARMS,count))))
    print(Counter(t['reason'] for t in coverage))
    table('missing.csv',coverage)
if __name__=='__main__':main()
