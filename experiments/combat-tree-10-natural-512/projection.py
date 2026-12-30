"""Investigate an existing native safety return on a single recorded fight. No scatter, no rescoring."""
from playrun import *
CASE='paired/T/0091.gz'
SOURCE='d868888a71d0220609e93ca5645e1e44a9d747ba8e932060bf3ef98607a9d755'
def replay():
    import controller10
    h=controller10.live
    h.pv.ac.OUT=h.pv.h.OUT=OUT;h.p.guard=guard
    verify()
    assert digest(OUT/CASE)==SOURCE
    rec=get(CASE)
    assert rec['token']==locked()
    x=rec['result'];w=x['world'];i=6
    f=w['ov_fights'][i];s=w['settled'][i];n=f['step']
    r=x['fights'][i]['result']
    assert f['enc']=='THIEVING_HOPPER_WEAK'and s['entry_step']==n
    z=dict(index=i,start=dict(step=n,prefix=w['tape'][:n],snapshot=f,enc=[f['enc'],f['room'],s['boss']],
         floor=f['floor'],act=f['entry']['act'],hp=s['entry'],before=s['before']))
    with closing(h.pv.g.Probe('g3'))as probe,controller10.controller(livework())as play:
        fresh=play(recover(h,probe,w['world'],z))
    for k in ('backend','tape','log','fees','settled','won','projection','drink','bars'):
        assert r[k]==fresh[k],k
    v,=[row for row in fresh['log']if row[-1].get('skip')=='projection']
    assert v==[6,2,99,46,{'skip':'projection','steps':0}]
    assert fresh['tape'][6:9]==[a[1]for a in s['actions'][6:9]]
    assert fresh['proof']['binding']['actions']==[a[2]for a in s['actions']]
    info('matched',save('projection.json',dict(at=now(),input=SOURCE,controller=FROZEN,receipt=v,
        capture=sha(raw([fresh[k]for k in ('tape','log','projection','fees')])),
        code=digest(HOME/'projection.py'),accepted=s['actions'][6:9])))
if __name__=='__main__':replay()
