"""Cold process repeatability and a deliberately wrong price for the independent checker."""
from audit10 import *
from copy import deepcopy
def test():
    f=locked()
    out=[]
    neg=0
    bun=p.bundle()
    with closing(Host(f['tag']))as h:
        for group,it in entries('both'):
            if it['rank']>2 and not (group=='legacy' and it['slot'] in ('2Elite-005','2Boss-025','2Boss-053')):continue
            r=source(it,h.probe,bun)
            rec,pin=panelrow(it,group,'T')
            assert rec['status']=='FULL'
            oldx=rec['result']
            # In memory law entries are tuples. Compare the same JSON wire type
            # as the original signed receipts, with no rounding of probabilities.
            live=h.play(r,f['cfg'])
            x=orjson.loads(orjson.dumps(live))
            if 'math' in x:
                assert all(tuple(t)==tuple(u) for t,u in zip(live['math']['law'],x['math']['law'],strict=True))
            assert all(x[k]==oldx[k]for k in ('tape','won','settled','paid','fees','projection','backend'))
            if x['backend']=='native':
                assert x['log']==oldx['log']
                c=tree(x,f['cfg'])
                if not neg and c['swaps']:
                    wrong=deepcopy(x)
                    e=next(z[-1]for z in wrong['log']if z[-1].get('best'))
                    e['teststat'][-1]+=1
                    try:tree(wrong,f['cfg'])
                    except AssertionError:neg+=1
                    else:raise AssertionError('price mutation admitted')
                n=c['trials']
            else:
                anchor(x,oldx);n=0
            out.append(dict(panel=group,slot=it['slot'],backend=x['backend'],trials=n,source=pin))
    assert len(out)==35 and neg==1
    info('repeat',len(out),sum(r['trials'] for r in out),save('parity.json',dict(checks=out,rejections=neg)))
if __name__=='__main__':test()
