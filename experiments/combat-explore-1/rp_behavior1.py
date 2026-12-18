"""Post hoc route and joint survival decomposition. No additional model or native calls."""
from service1 import *
from itertools import takewhile
def divergence(x,y):
    a=x['world'];b=y['world']
    same=pair_check(x,y);tape=a['tape'];right=b['tape']
    cross=next((i for i,(l,r) in enumerate(zip(tape,right)) if l!=r),min(len(tape),len(right)))
    assert cross>=same
    va={t['step']:t for t in a['search_log'] if same<=t['step']<=cross and 'scores' in t}
    vb={t['step']:t for t in b['search_log'] if same<=t['step']<=cross and 'scores' in t}
    common=[i for i in sorted(set(va)&set(vb)) if [v['actions'] for v in va[i]['options']]==[v['actions'] for v in vb[i]['options']]]
    diffs=[i for i in common if va[i]['scores']!=vb[i]['scores']]
    out=dict(eligible=int(first(a)!=None),scored=int(bool(common)),changed_score=int(bool(diffs)),same_prefix=same,
             changed=int(tape!=right),same_end=int(a['ov_end']==b['ov_end']),outcome_diff=int(x['status']!=y['status']))
    if tape!=right:
        act=[v for v in a['ov_fights'] if v['step']<=cross][-1]
        assert act['room'] in TIERS and act['entry']['act']==2
        out.update(room=act['room'],at=cross,distance=cross-same)
    return out
def main():
    safe(True);gc.disable();p=Z/'main'
    names={'W':W,'G':'G26121881','E':'E26121881'}
    splits=[];hashes=read(p/'frozen.json')['models']
    for i,(s,ref,_,ok) in enumerate(sorted(obj(p/'natural.json.gz')['parents'])):
        assert ok
        x=load(ref)['arms']
        for name,a in x.items():assert a['network']==(WEIGHT['hash'] if name==W else hashes[name]['hash'])
        for pair in ['EG','EW','GW']:
            a,b=pair
            splits.append(dict(pair=pair,origin=i,**divergence(x[names[a]],x[names[b]])))
    result=[]
    for pair in ['EG','EW','GW']:
        v=[r for r in splits if r['pair']==pair]
        result.append(dict(pair=pair,rooms=Counter(i['room'] for i in v if i['changed']),**{k:sum(r[k] for r in v) for k in ['eligible','scored','changed_score','changed','same_end','outcome_diff']}))
    print(result,flush=True)
    table('divergence.csv',splits)
    allrows=obj(p/'rechecked.json.gz')['solo']
    summary={}
    for room in TIERS:
        groups=defaultdict(list)
        for item in allrows:
            if item['key'][1]!=room:continue
            v={r['name']:r for r in item['answers']}
            for seed in TRAIN:
                e=v['E'+str(seed)];g=v['G'+str(seed)]
                label=('win' if e['win'] else 'death')+'_'+('win' if g['win'] else 'death')
                groups[label].append(e['hp']-g['hp'])
        summary[room]={k:dict(n=len(v),hp=sum(v)) for k,v in groups.items()}
    print(summary,flush=True)
    emit('decomposition.json',dict(transfer=result,survival=summary,score=sha(L/'scores.json'),raw=pin(p/'natural.json.gz')))
if __name__=='__main__':main()
