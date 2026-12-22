"""Independent predictions, update accounting and retention totals for all complete seed blocks."""
from lab import *
import lesson5 as f
from integer_check import truth_all,execute,eq
def verify(seeds,cold):
    data,ids=f.validate();truth_all(data)
    cases,_,x,y=data
    spec=js('five-lock.json')
    assert spec['order']==f.choose_templates()
    master=js('five-results.json')
    assert master['seeds']==seeds
    by=readtab('five-curve');retain=readtab('five-retention')
    pair=readtab('five-paired')
    bins=defaultdict(list)
    for i,(n,k,h,j)in enumerate(cases):bins[n,k].append(i)
    allout={};examined=0;reproduced=0
    for s in seeds:
        base={}
        for a,source in f.ROUTES.items():
            d=f.Y/f'{a}-{s}'
            tag=js(d/'identity.json')
            assert (a,s)==(tag['arm'],tag['seed'])
            if source:
                b=D/'inverse-fit'/source[0]/str(s)/f'{source[1]}.pt'
                assert tag['parent']==fh(b)
            assert tag['plan']==master['lock']==fh('five-lock.json')
            states={}
            for r in sorted(d.glob('*.json')):
                if not r.stem.isdigit():continue
                step=int(r.stem);v=js(r);states[step]=v
                assert v['update']==step and v['sha']==fh(r.with_suffix('.pt'))
                if step:assert sum(v['n'].values())==step-v['from_step']>0
                if a=='init':base[step]=v['rng'][0]
                if step in f.STAGES:assert v['rng'][0]==base[step]
            m=max(states);assert m==4096
            while m:m=states[m]['from_step']
            track={}
            for step in f.STAGES:
                z=get_np(d/f'{step}.npz')
                assert js(d/f'{step}-query.json')['hash']==fh(d/f'{step}.npz')
                pred,fields=execute(z['path'],x,True)
                valid=pred==y
                exact=valid[:,16:].all(1)
                eq(z,fit=valid[:,:16].all(1),correct=exact,n=valid[:,16:].sum(1),regular=valid[:,16:80].all(1),large=valid[:,80:].all(1))
                track[step]=exact
                examined+=len(y)
                if cold and step in (0,64,4096):
                    from five_fit import read,inv
                    net,opt,streams=read(d,s,a,step)
                    path,hit,available,quality=inv.peel_batch(net.eval(),x[:,:,:16].copy(),y[:,:16].copy(),4)
                    eq(z,path=path,fit=hit.sum(1)>0,allowed=available.sum(1))
                    reproduced+=len(y)
                safety()
            allout[s,a]=track
            for row in by:
                if (row['arm'],int(row['seed']))!=(a,s):continue
                ids0=bins[int(row['k']),row['topic']]
                assert (len(ids0),int(track[int(row['step'])][ids0].sum()))==(int(row['n']),int(row['ok']))
            for row in retain:
                if (row['arm'],int(row['seed']))!=(a,s):continue
                q=bins[int(row['k']),row['topic']]
                t,u=int(row['start']),int(row['end'])
                paths=[tuple(track[h][j]for h in f.STAGES if t<=h<=u)for j in q]
                assert int(row['lost'])==sum(p[0]and not p[-1]for p in paths)
                assert int(row['gain'])==sum(p[-1]and not p[0]for p in paths)
                assert int(row['always'])==sum(all(z)for z in paths)
                assert int(row['recovered'])==sum(z[0]and z[-1]and not all(z)for z in paths)
        print(now(),s,examined,reproduced,flush=True)
    for row in pair:
        s=int(row['seed']);t=int(row['dose'])
        h=allout[s,row['trial']];alt=allout[s,row['ref']]
        ix=np.asarray(bins[int(row['k']),row['topic']])
        joint=ix[~(h[0][ix]|alt[0][ix])]
        assert int(row['common_miss'])==len(joint)
        assert int(row['common_a'])==h[t][joint].sum()and int(row['common_b'])==alt[t][joint].sum()
        assert abs(h[t][ix].mean()-alt[t][ix].mean()-float(row['delta']))<1.e-10
    assert examined==master['answers']
    if cold:
        assert reproduced*7==examined*3
        print(put('five-verified.json',dict(source=fh('five_verify.py'),plan=master['lock'],checked=examined,cold=reproduced,paired=len(pair),transition=len(retain),curves=len(by),seeds=seeds)))
if __name__=='__main__':
    with job('five-verify'):verify(js('five-results.json')['seeds'],'cold'in sys.argv)
