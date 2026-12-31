"""Targeted public restoration. Only the past is forced in N. Force stop separately as a counterfactual."""
from host_f6 import *
from audit_f6 import prove
def restore():
    z=get(W/'before/C/w0522Normal.gz');tape=z['result']['world']['tape']
    shadow=get(W/'roots/J/w0522Normal.gz')['result']['world']['search_log']
    with closing(Engine('cold1'))as e:
        for j in [9,10]:
            l=next(t for t in shadow if t['step']==j)
            n=l['f6'];k=n['shadow'];o=n['offer']
            assert o['kinds'][k]=='pay'
            halt=o['words'][o['kinds'].index('stop')]
            for m,q in [('N',[]),('stop',halt),('legacy',o['words'][0])]:
                do(e,z['case'],z['b'],m,dict(mode=2,detail=True),W/f'pay/{m}/{j}.gz',dict(audit_force=tape[:j]+q))
        record(HOST/'pay.json',e.identity())
def check():
    guard(True);setup();rows=[]
    with closing(pv.Verify())as p:
        for j in (9,10):
            for mode in ('N','stop','legacy'):
                z=get(W/f'pay/{mode}/{j}.gz')
                proof=prove(p,z)
                record(W/f'paid/{mode}/{j}.gz',proof)
                w=z['result']['world'];frames=proof['frames']
                if mode=='N':
                    l=w['search_log'][0];f=l['f6'];o=f['offer']
                    assert l['step']==j and o['kinds'][f['pick']]=='pay'
                    u=j+len(f['commit'])-1
                    assert frames[u]['board']['energy']>frames[u+1]['board']['energy']
                word=f['commit']if mode=='N'else z['offline']['audit_force'][j:]
                v=j+len(word)-1
                rows.append(dict(j=j,arm=mode,path='.'.join(map(str,word)),action=frames[v]['detail'][word[-1]],
                    before=frames[v]['board']['energy'],after=frames[v+1]['board']['energy'],win=int(proof['native']['won']),
                    score=f['price']['values'][o['words'].index(word)],hp=proof['native']['settled']))
    print(rows);table('PAY',rows)
if __name__=='__main__':(restore if sys.argv[1]=='play'else check)()
