from fastlane import *
from concurrent.futures import ProcessPoolExecutor
def test(s):
    gate(1500000000)
    original=pin(X/'engineering'/f'{s}.json.gz')
    old=obj(open_pin(original))['data']
    d,x,v=play(s)
    assert d['status']==old['status']
    same(old['world'],x)
    assert d['world']['tape']==old['world']['tape']
    def qs(info):
        return [(k,q['step'],q['chosen'],q['applied'],[[t['key'],t.get('actions')] for t in q['samples']])
                for k in ('b_receipts','c_receipts') for q in info['result'][k]]
    assert qs(old)==qs(d)
    f=put(X/'engineering/speed'/f'{s}.json.gz',dict(source=original,data=d,compact=v))
    print(s,v['seconds'],f['bytes'],flush=True)
    return f
def pilot():
    start=time.perf_counter()
    seeds=obj(REG)['roles']['probe'][:12]
    with ProcessPoolExecutor(2,initializer=setup) as pool:
        refs=list(pool.map(test,seeds))
    print(put(X/'engineering/tp8.json',dict(seeds=seeds,refs=refs,wall=time.perf_counter()-start,environment=ENV)))
if __name__=='__main__':pilot()
