"""Isolate the effect of the second-hand action on the same simulation grid.
The oracle column is an illegal diagnostic upper envelope and never scored as a live decision."""
from hub7 import *
from grid7 import checkfold
from evidence7 import rank
def multi(q,words,stats):
    tally=Counter()
    def value(u):
        if 'recourse'not in u:return [u['score']]*3
        checkfold(u,'cross',stats)
        k=u['recourse']
        grid=[[c['score']for c in r]for r in k['inner']]
        oracle=st.fmean(max(r)for r in grid)
        tally.update(grids=1,calls=len(grid),multiGrid=len(k['actions'])>1,
             distinct=int(len(set(k['choices']))>1),changes=sum(a>0 for a in k['choices']),
             gain=u['score']-k['prior'],bias=oracle-u['score'])
        return [k['prior'],u['score'],oracle]
    packed=q['steps'][-1];prior=q['base']
    c0,r=q['steps'][:2]
    t0=c0['values']
    roll=dict(zip(r['job']['indices'],r['values'],strict=True))
    scores=[[None]*len(words)for _ in range(3)]
    for i,col in zip(q['focus'],packed['evidence'],strict=True):
        if any('error'in z for z in col):
            tally['uncertain']+=1;continue
        for j,ys in enumerate(zip(*(value(x)for x in col))):
            scores[j][i]=.2*t0[i]+.35*roll[i]+.45*st.fmean(ys)
    def choose(v):
        if v[0]is None or v[prior]is None:return prior
        pick=rank(v,1.,True)
        if pick and pick!=prior and v[pick]<v[prior]+.35:return prior
        return pick
    fixed,cross,peek=map(choose,scores)
    assert cross==q['pick']
    tally.update(reopened=1,overrule=int(cross!=prior),rewritten=int(fixed!=cross),optimismSwitch=int(cross!=peek))
    return fixed,cross,peek,tally,scores
def run(label,arm,tab='RESPONSE',folder='hard'):
    test=arm.replace('cross','fixed')
    total=Counter();allrows=[];compiled=Counter()
    for num,(r,b)in enumerate(panel(folder)):
        name=r['id']
        z=get(W/label/arm/(name+'.gz'))
        assert z['case']==r and z['b']==b and not z.get('offline')
        w=z['result']['world'];key=W/label/test/(name+'.gz')
        alt=get(key)['result']['world']if key.exists()else None
        if alt:
            entries={x['step']:x for x in alt['search_log']}
        track=True
        for l in w['search_log']:
            u=l['f6'];o=u.get('offer',{});q=u.get('result7')
            j=l['step']
            if alt and track:
                assert j in entries
                other=entries[j]['f6']
            if not q or len(q['steps'])<3:
                if alt and track:assert u['commit']==other['commit']
                continue
            assert q['steps'][2]['job']['policy']>=300
            base,choice,peak,x,scores=multi(q,o['words'],compiled)
            total.update(x);a=q['base'];f=int(alt is not None and track)
            if f:
                assert o['words']==other['offer']['words']
                assert base==other['pick'] and other['result7']['focus']==q['focus']
                if choice!=base:
                    track=False;total.update(first=1,firstDelta=w['settled'][0]['hp']-alt['settled'][0]['hp'])
            row=dict(id=name,j=j,turn=l['turn'],decision=q['initial'],previous=a,hold=base,current=choice,oracle=peak,
                candidates=len(o['words']),allocated=len(q['focus']),grids=x['grids'],competitions=x['multiGrid'],
                calls=x['calls'],innerSwitch=x['changes'],responseLift=x['gain'],maxBias=x['bias'],shared=f,
                first=int(f and base!=choice),natural=w['settled'][0]['hp']-alt['settled'][0]['hp']if f and base!=choice else '',
                initialPrice=q['prior'][a],basePrice=scores[1][a],selectedPrice=scores[1][choice],
                chosen=o['kinds'][choice],word='.'.join(map(str,o['words'][choice])))
            allrows.append(row)
        if alt and track:assert w['tape']==alt['tape']
        if num%50==0:pulse('unroll')
    table(tab,allrows)
    log(H/(tab+'.json'),dict(primary=arm,control=test,count=total,audit=compiled))
    print(total,compiled)
if __name__=='__main__':run(*sys.argv[1:])
