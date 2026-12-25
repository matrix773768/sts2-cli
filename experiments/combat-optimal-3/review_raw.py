"""Regenerate all recorded decision histories from original native action indices."""
from tables3 import *
def main():
    assert __debug__
    c=Counter();lab=Lab()
    for i,a in cases(True):
        expected={(x['master'],x['arm']):x for x in read(bestfile(i,a))}
        for s,j,k,init in read(K/'design.json')['pairs']:
            if i!=j:continue
            pair=read(rawfile(i,a,s));n=seed(s,i,a)
            assert (pair['master'],pair['i'],pair['a'],pair['k'])==(s,i,a,k)
            if a==0:assert pair['init']==init
            for arm,cap in zip('PW',[192,2816]):
                x=expected.pop((s,arm));w=pair[arm]
                assert w['world']==n and w['por']['cap']==cap and not w['por']['counts'][0]
                f=lab(seed=n,init=True,actions=w['tape'])
                assert sha(raw(f))==x['digest'] and sha(raw(f[0]))==pair['init']
                m=Counter();g,l,history=replay(n,f,m)
                assert rid(g)==k and l==x['loss'] and m['win']==x['win']
                assert m['win']+m['death']==1 and w['end']==[[bool(m['win']),f[-1]['settled']]]
                logs={z['step']:z for z in w['log']}
                assert all(q['stats']['steps']<=cap for q in w['log'])
                for p,h in zip(x['log'],history,strict=True):
                    assert raw([p['off'],p['start'],p['act'],p['paid']])==raw(h)
                    rec=logs.get(h[0],{})
                    assert p['chosen']==rec.get('chosen') and p['n']==len(rec.get('options',[]))
                    scores=rec.get('scores')or []
                    j0=p['chosen']
                    assert p['score']==(scores[j0]if j0 is not None and 0<=j0<len(scores)else None)
                    assert p['top']==max((scores[j]for j in p['best_indices']if j<len(scores)),default=None)
                    c['segments']+=1
                c['fights']+=1;c['steps']+=m['step'];c['deaths']+=m['death']
        assert not expected
        if a==0:print(i,c,now(),flush=True)
    lab.close()
    assert c==Counter(fights=16440,steps=217455,segments=79299,deaths=10)
    print('OK',c,now())
if __name__=='__main__':main()
