"""Paired ablation of the explicit hand forecast. No selection on damage or survivors.
Each stream can nominate its first disagreement. Exact duplicate probes are pooled."""
from hub7 import *
import pairs7
from math import sqrt
def collect(i):
    seed=int(i)
    main='G_full_mix_2_3_'+i;other='G_gap_mix_2_3_'+i
    d=get(H/f'perf/mix{i}.gz')[main]
    g=get(H/f'perf/fair{i}.gz')[other]
    found=[]
    nodes=Counter();cells=[]
    for a,b in zip(d,g,strict=True):
        name=a['r']['id'];assert name==b['r']['id']
        p,v=[get(W/label/m/(name+'.gz'))['result']['world']for label,m in [('mix'+i,main),('fair'+i,other)]]
        for la,lb in zip(p['search_log'],v['search_log']):
            x,y=la['f6'],lb['f6'];j=la['step']
            assert lb['step']==j and v['tape'][:j]==p['tape'][:j]
            assert la['options']==lb['options']and la.get('scores')==lb.get('scores')
            nodes['shared']+=1
            if 'result7'not in x:assert x['commit']==y['commit'];continue
            u,w=x['result7'],y['result7']
            assert x['offer']['words']==y['offer']['words'] and u['steps'][:2]==w['steps'][:2]
            if 'focus'not in u:assert x['commit']==y['commit'];continue
            assert u['prior']==w['prior']and u['base']==w['base']
            left=u['steps'][2:];right=w['steps'][2:]
            change=frozenset(u['focus'])!=frozenset(w['focus'])
            gate=bool(left)!=bool(right)
            nodes.update(priced=1,windows=bool(u['windows']),setChanged=change,gateChanged=gate,
                         changedWithBudget=gate or (change and bool(left)))
            if x['commit']==y['commit']:continue
            nodes['flip']+=1
            assert u['windows']
            x1=x['pick'];y1=y['pick']
            words=[y['commit'],x['commit']]
            t=dict(id=name,j=j,cell=a['r']['cell'],donor=a['r']['donor'],prefix=p['tape'][:j],turn=la['turn'],
                   words=words,scope='signal',tags=[o['offer']['kinds'][o['pick']]for o in (y,x)])
            key=sig([name,t['prefix'],words]);t['key']=key;found.append(t)
            cells.append(dict(key=key,id=name,seed=seed,j=j,turn=la['turn'],anchor=u['base'],old=y1,new=x1,cell=t['cell'],
                setChanged=int(change),gateChanged=int(gate),fullRuns=int(bool(left)),noWindowRuns=int(bool(right)),
                oldFocus='.'.join(map(str,w['focus'])),newFocus='.'.join(map(str,u['focus'])),
                qOriginal=u['prior'][x1]-u['prior'][y1],actualGap=b['r']['hp'],actualFull=a['r']['hp'],
                realized=a['r']['hp']-b['r']['hp']))
            break
        else:assert v['tape']==p['tape']
    print('forecast',seed,nodes,len(found),flush=True)
    log(H/f'forecast{i}.json',dict(counter=nodes,first=cells,rows=found))
def new():
    unique={};cells=[]
    for i in range(5):
        z=get(H/f'forecast{i}.json')
        cells+=z['first']
        for r in z['rows']:unique.setdefault(r['key'],r)
    rows=[dict(r,index=q)for q,r in enumerate(unique.values())]
    print('total',len(cells),len(rows),'entrances',len(set(x['id']for x in rows)),flush=True)
    log(H/'signalPairs.json',dict(group='hard',rows=rows,cases=cells))
    stamp('RESOURCE_SIGNAL',dict(controls='G_full_mix and G_gap_mix. Same 384-edge generation and C prices. Gate 2, threshold .3. Five internal seeds.',
           price='No realized-payment cuts. First disagreement per fight per stream. Duplicate exact probes shared. Common Fast384 with 64 fresh family 56 tickets per pair.'),
           extra=[H/'signalPairs.json']+[H/f'forecast{i}.json'for i in range(5)],modules=['signal7.py'])
def run(part='0',parts='1'):
    original=pairs7.load('signalPairs')
    assert 0<=int(part)<int(parts)
    todo=[t for t in original[int(part)::int(parts)] if not (W/'signalPrice'/('%04d.gz'%t[0]['index'])).is_file()]
    print(len(todo),'remaining on',part,'of',parts,flush=True)
    if not todo:return
    items=todo[:12]
    def save(p,x):
        if p.parent==H/'jobs':p=p.with_name('signal_from_'+str(items[0][0]['index'])+'.json')
        log(p,x)
    pairs7.log=save
    pairs7.load=lambda _:items
    pairs7.batch('signalPrice','quick1','signalPairs','Pack_384_control_U_0_0_6',56,64)
def readout():
    a=get(H/'signalPairs.json')
    check=get(H/'jobs/checksignalPrice.json')
    assert check['states']['samples']==len(a['rows'])*128
    lines=[];bets={}
    for x in a['rows']:
        n=x['index']
        trial=get(W/'signalPrice'/f'{n:04}.gz')
        assert trial['o']==x and trial['mode']=='Pack_384_control_U_0_0_6'and trial['cfg'][1]==56 and len(trial['samples'])==64
        d=[t[1]['hp']-t[0]['hp']for t in trial['samples']]
        mean=st.fmean(d);err=st.stdev(d)/8.
        bets[x['key']]=dict(idx=n,wordsOld='.'.join(map(str,x['words'][0])),wordsNew='.'.join(map(str,x['words'][1])),
                      delta=mean,stderr=err,up=int(mean>1.96*err+1e-6),down=int(mean< -1.96*err-1e-6))
    for x in a['cases']:lines.append(dict(x,**bets[x['key']]))
    table('SIGNAL',lines)
    table('SIGNAL_COUNTS',[dict(seed=i,**get(H/f'forecast{i}.json')['counter'])for i in range(5)])
    print('conditional',len(bets),st.fmean(x['delta']for x in bets.values()),sum(x['up']for x in bets.values()),
        sum(x['down']for x in bets.values()),'all',len(lines),sum(x['realized']for x in lines))
if __name__=='__main__':dict(collect=collect,new=new,run=run,check=readout)[sys.argv[1]](*sys.argv[2:])
