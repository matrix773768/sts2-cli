"""A separate reader for all public-route rolls and all admissible starts.
Recompute events and complete physical tapes without requesting decisions."""
from portfolio5 import *
import realpw5
def gamecheck(p,v,arm,name,inp,init):
    tape=[e['tap']for e in v['events']]if arm=='blade'else v['tape']
    frames=p(**inp,actions=tape)
    assert len(frames)==1+len(tape)and 0<len(tape)<=180
    assert [f['index']for f in frames[1:]]==tape
    assert sha(raw(frames[0]))==init
    assert 'board' not in frames[-1]and v['terminal']==sha(raw(frames[-1]))
    assert all(0<=j<len(f['detail'])for j,f in zip(tape,frames))
    assert all('board'in f for f in frames[:-1])
    cost=sum(max(0,x-y)for f in frames[1:]for x,y in f['paid'])
    assert cost==v['paid'if arm=='blade'else 'loss']and v['dead']==int(not frames[-1]['settled'])
    return [name,cost,v['dead'],len(tape),sha(raw(frames))]
def review():
    cfg=locked();rows=[]
    assert read(J/'coverage/portfolio.json')==cohort('transfer')
    for dom in ('transfer','dev'):
        p=Probe('g3');ranks=cohort(dom)
        repeat=dict(read(J/f'realpw/{dom}-repeat.json')['rows'])
        assert len(ranks)==len(repeat)
        for row in reversed(ranks):
            k=row['rank'];arm=row['agent']
            ref=realpw5.path_name(k,dom);z=read(ref)
            assert repeat[k]==hashfile(ref) and z['source']==row['source']
            for name in ('P','W'):
                a=z['receipts'][name]
                assert a['loss']==sum(max(0,s-t)for group in a['events']for s,t in group)
            seed=z['receipts']['P']['hashes'][0]
            assert seed==z['receipts']['W']['hashes'][0]
            inp=prefix(k,dom)
            for key in list(inp):
                if key.startswith('prior_'):del inp[key]
            r=record(k,dom,arm);v=read(r)
            if dom=='dev':assert [arm,hashfile(r)]==cfg['development'][str(k)]
            out=dict(k=k,domain=dom,agent=arm,pw=hashfile(ref),hash=hashfile(r),rows=[],initial=seed)
            if arm!='none':
                if arm in ('fixed','finite'):
                    assert v['verified']and v['pass_all']
                    a=v['course'];extras=v['random']
                else:
                    assert v.get('passed')or v.get('checked')
                    a=v['first']['row'];extras=v.get('random',v.get('jitter'))
                assert len(extras)==(12 if dom=='dev'else 10)
                for name,b in [('chosen',a)]+list(enumerate(extras)):
                    out['rows'].append(gamecheck(p,b,arm,name,inp,seed))
            rows.append(out)
        p.close()
    print(len(rows),Counter(a['agent']for a in rows),sum(len(z['rows'])for z in rows),sum(q[3]for z in rows for q in z['rows']),now(),flush=True)
    store('coverage/cold-portfolio.gz',dict(rows=rows,at=now(),code=hashfile(HOME/'expread5.py')))
if __name__=='__main__':review()
