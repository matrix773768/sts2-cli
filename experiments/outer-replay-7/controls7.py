"""Exploratory tie and coverage sensitivities. These do not determine any model or choice."""
from metrics7 import *
from pathlib import Path
import orjson,zlib

def read(f):
    return orjson.loads(zlib.decompress(f.read_bytes(),31))

def analyze(path):
    problems=read(path/'problems.json.gz')
    choices=read(path/'lock.json.gz')
    index={(v['t']['group'],v['t']['id'],v['t']['enemy']):v for v in choices['rows']}
    measured=read(path/'observations.json.gz')
    pooled=[]
    repetition=[]
    for name in ('confirm','late','half','lateHalf','confirm2'):
        trials=measured[name]
        for b in trials:
            t=b['t']
            u=problems[t['id']]
            locked=index[name,t['id'],t['enemy']]
            sel=locked['choice']
            a,r=sel['progress'],sel['resource']
            history=u['menus'][0]['history']
            assert 0<=history<=3
            l,d,z=cols(b)
            masks={'resource':(r,), 'resource_tie_mean':(3,) if r==3 else (0,1,2),
                'logged_pick':(history,), 'uniform':(0,1,2,3), 'skip':(3,)}
            # All real offers have the same representation for the resource arm.
            rp=np.asarray(locked['p']['resource'])[:,1]
            assert np.ptp(rp[:3])<1.e-4
            for tag,ref in masks.items():
                pooled.append(dict(group=name,baseline=tag,id=u['id'],seed=u['seed'],act=u['act'],enemy=t['enemy'],
                    gain=float(l[list(ref)].mean()-l[a].mean()),death_pp=float((d[a].mean()-d[list(ref)].mean())*100),
                    selected=a,reference=list(ref),skip=int(a==3),reference_skip=int(3 in ref)/len(ref)))
        for (uid,),blocks in groups([v['t'] for v in trials],['id']).items():
            if len(blocks)!=2:continue
            for arm in ARMS:
                left,right=[index[name,uid,t['enemy']]['choice'][arm] for t in blocks]
                repetition.append(dict(group=name,id=uid,arm=arm,act=problems[uid]['act'],seed=problems[uid]['seed'],
                                      same=int(left==right),first=left,second=right))
    result=[]
    for (name,tag),v in groups(pooled,['group','baseline']).items():
        p=paired(v,'gain')
        mort=paired(v,'death_pp')
        result.append(dict(group=name,baseline=tag,**p,death_delta=mort['delta'],death_lo=mort['lo'],death_hi=mort['hi'],
                       cells=len(v),skip=worldmean(v,'skip'),reference_skip=worldmean(v,'reference_skip')))
    return dict(controls=result,control_pairs=pooled,enemy_change=repetition)

if __name__=='__main__':
    folder=Path(__file__).resolve().parent/'results'
    for k,records in analyze(folder).items():write_csv(folder/(k+'.csv'),records)
