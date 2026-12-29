"""Trusted outer controller. Only genuine combat observations reach TREE9."""
from lab9 import *
from take9 import p2,registry,complete
from make8 import binary as oldbinary
import carrier8
def attach():
    ss=p2()
    assert ss.lab.bridge.proc is None and digest(ss.lab.bridge.exe)==ss.BINARY_HASH
    ss.lab.bridge.exe=oldbinary('relay2')
    return ss
def live(ss,h,z,cfg):
    fights=[]
    def decide(q):
        if q['prefix'] is not None:
            assert q['step']==len(q['prefix'])
            x=h.ask(seed=z['seed'],prefix=q['prefix'],**cfg)
            fights.append(dict(offset=q['step'],result=x))
            if 'gap' in x:return -1
        last=fights[-1];row=last['result']['rows'][q['step']-last['offset']]
        assert row['k']==q['key']
        return row['a']
    a=carrier8.run(ss,z['seed'],decide);w=a['world']
    assert len(w['ov_fights'])==len(fights)
    for e,q in zip(w['ov_fights'],fights):
        assert e['step']==q['offset']
        if 'gap' not in q['result']:assert q['result']['entry']['enc'][:2]==[e['enc'],e['room']]
    if a['valid']:
        for q,e in zip(fights,w['settled'],strict=True):
            r=q['result'];assert [j[1] for j in e['actions']]==r['tape']
            assert (e['hp'],e['win'],e['potions'])==(r['hp'],r['won'],r['drinks'])
    a.update(fights=fights,tag=h.tag,cfg=cfg)
    return a
def exercise(tag,n):
    ss=attach()
    try:
        with closing(Tree(tag)) as host:
            for j,z in enumerate(registry('dev')[:n]):
                k=f'dev/natural/{tag}/{j}.gz'
                if (OUT/k).exists():continue
                t=live(ss,host,z,dict())
                save(k,orjson.dumps(t))
                info(tag,j,t['status'],len(t['fights']),t['fights'][-1]['result'].get('gap'),t['wall']/1e9)
    finally:ss.lab.close()
if __name__=='__main__':exercise(sys.argv[1],int(sys.argv[2]))
