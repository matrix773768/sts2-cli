"""Offline divergence finder using only previously committed tapes and fresh G3 replay."""
from match8 import *
def concise(c):
    return c['kind']+'+'*c['level']
def point(f):
    b=f['board']
    return dict(turn=b['turn'],hp=b['hp'],energy=b['energy'],armor=b['block'],draw=sum(n for _,n in b['bag']),top=[concise(c)for c in b['top']],
        hand=[concise(c)for c in b['hand']],items=b['potions'],foes=[(t['hp'],t['block'],t['attack'])for t in b['enemies']])
def action(f,i):
    t=f['detail'][i];b=f['board']
    if t.startswith('PlayCard'):
        j=int(re.search(r'\d+',t).group());k=b['hand'][j]
        return concise(k)+('→'+t.split('Some(')[1].split(')')[0]if 'Some('in t else '')
    if t.startswith('DrinkPotion'):
        j=int(re.search(r'\d+',t).group())
        return b['potions'][j]+('→'+t.split('Some(')[1].split(')')[0]if 'Some('in t else '')
    if t=='EndTurn':return 'End'
    return t
def story(p,x,r,record,arms):
    traces={};info={}
    for arm in arms:
        z=record[arm]
        seq=p(**x['request'],actions=z['tape'])
        check.history(seq[0],x['request'])
        assert [sha(raw(y))for y in seq]==z['hashes'] and z['loss']==sum(z['bills'])
        trace=[(action(f,i),c,point(f))for f,i,c in zip(seq[:-1],z['tape'],z['bills'],strict=True)]
        info[arm]=dict(loss=z['loss'],death=z['death'],drink=z['drink'],discard=z['discard'],settled=z['settled'],tape=z['tape'])
        traces[arm]=trace
    refs={}
    for arm in arms[1:]:
        base=arms[0]
        edge=next((i for i,(a,b)in enumerate(zip(record[base]['tape'],record[arm]['tape']))if a!=b),None)
        k=next((i for i,(u,v)in enumerate(zip(traces[base],traces[arm]))if u!=v),None)
        if k is not None:
            refs[arm]=dict(first_index=edge,first_detail=k,common=traces[arm][k][2]==traces[base][k][2],
              pair=[traces[t][k][0]for t in [base,arm]],at=traces[base][k][2])
    return dict(key=key(r),rank=r['rank'],summary=info,traces=traces,diverge=refs)
def run(label,prior,arm,*numbers):
    path=Z/'paired'/label;sid=read(path/'0.gz')['schedule']
    v,pool,entries=inputs(sid)
    p=Probe('g3');res=[]
    try:
        for i in map(int,numbers):
            r=pool[i]
            a,b=(read(Z/f'paired/{q}/{i}.gz')for q in [label,prior])
            assert key(r)==a['key']==b['key']
            item=story(p,entries[r['entry']],r,dict(b['results'],**a['results']),arm+'PW')
            print(r['rank'],[(k,z['loss'])for k,z in item['summary'].items()],item['diverge'].get('P'),flush=True)
            res.append(item)
    finally:p.close()
    save(f'study/story-{label}-{arm}-{numbers[0]}.gz',res)
if __name__=='__main__':run(*sys.argv[1:])
