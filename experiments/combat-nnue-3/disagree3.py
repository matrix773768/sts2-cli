"""Performance difference audit on the child's visited states. Independent
shifts are shared only across actions, never with selection or evaluation."""
from series3 import *
from pilot3 import qpair,delta

def review(group,part,letter):
    cfg=valid()
    assert get('lock.json')['diagnostic']==pin(HOME/'disagree3.py')
    assert group=='L' and letter=='a'
    base,child=('G1','G2a') if part==2 else ('G2a','G3a')
    out=OUT/('gaps'+str(part))
    out.mkdir(exist_ok=True)
    save(out/'spec.json',dict(lock=pin(OUT/'lock.json'),parent=verify_weight(base),child=verify_weight(child),votes=cfg['audit'],
        selection='all L, all conditions, child states, unique keys weighted by visits'))
    def one(k):
        with service(BUILD,base) as older,service(BUILD,child) as new:
            for r in sel(group,cfg)[k::cfg['workers']]:
                rank=r['rank']
                if (out/(rank+'.gz')).exists():continue
                guard()
                events=[]
                by={}
                choices=Counter()
                repeated={}
                for i,data in enumerate(load(group,r)):
                    run=data[child]
                    frames=trace(new,r,run)
                    auto=turns=0
                    for j,(state,step) in enumerate(zip(frames,run['steps'],strict=True)):
                        v=unpack(step)
                        if v['auto']:
                            tag='first' if not auto else 'later' if turns else 'within'
                            choices[tag]+=1
                            key=sha(raw([r['key'],state]))
                            if key not in repeated:
                                a=send(older,'menu',r,*state,'G',12,24)
                                b=send(new,'menu',r,*state,'G',12,24)
                                assert a['D'][0][:2]==step[:2] and b['D'][0][:17]==step[:17]
                                assert [u[:11] for u in a['A']]==[u[:11] for u in b['A']]
                                p=a['D'][0][2];q=v['ix']
                                repeated[key]=(p,q)
                                if p!=q:
                                    val=qpair(older,r,state,1,cfg['audit'],key,[p,q],f'child{part}')
                                    assert all(item[:4]==b['A'][item[0]][:4] for z in val for item in z['rows'])
                                    d=delta(val,p,q)
                                    pred=(b['A'][p][-1]-b['A'][q][-1])/1000
                                    assert pred>=0 and p==min(range(v['count']),key=lambda n:a['A'][n][-1])
                                    by[key]=dict(state=state,p=p,q=q,menu=b['A'],parent=a['A'],rescore=val,delta=d,estimate=pred)
                            p,q=repeated[key]
                            assert q==v['ix']
                            if p!=q:
                                events.append(dict(pos=j,condition=i,tag=tag,turns=turns,key=key))
                            auto+=1
                        turns+=v['turn']
                save(out/(rank+'.gz'),dict(events=events,prices=by,choices=choices))
                if k==0:print('disagreement',child,rank,len(events),len(by),flush=True)
    with ThreadPoolExecutor(cfg['workers']) as pool:list(pool.map(one,range(cfg['workers'])))
if __name__=='__main__':
    for v in sys.argv[1:]:review('L',int(v),'a')
