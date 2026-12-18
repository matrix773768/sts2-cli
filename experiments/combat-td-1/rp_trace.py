"""Verify the tape reader against the certified history before authorizing recovery."""
from night import *
from rp_history import AUD
B=X/'build/ready.json'
class Trace:
    def __init__(self):
        auth=read(B)
        assert auth['overlay']==sha(HERE/'retracer.rs')
        self.p=subprocess.Popen([str(open_pin(auth['binary']))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def run(self,s,t):
        self.p.stdin.write(packed(dict(seed=s,tape=t))+b'\n')
        self.p.stdin.flush()
        line=self.p.stdout.readline()
        assert line,(s,self.p.poll())
        x=orjson.loads(line)
        assert 'failure' not in x,(s,x)
        assert x['seed']==s and x['steps']==len(t) and not x['open']
        return x
    def close(self):
        self.p.stdin.close();self.p.stdout.close()
        assert self.p.wait(timeout=30)==0
def same(w,x):
    assert x['count']==len(w['settled']) and x['fingerprint']==w['hash'],(x['count'],len(w['settled']),x['fingerprint'],w['hash'])
    assert x['end']==w['ov_end'],[k for k in x['end'] if x['end'][k]!=w['ov_end'][k]]
    es={e['step']:e['entry'] for e in w['ov_fights'] if e['entry']['act']>=2}
    actual=[f for f in w['settled'] if f['entry_step'] in es]
    assert len(es)==len(actual)
    for a,b in zip(actual,x['fights'],strict=True):
        assert b['permanent']==es[a['entry_step']]
        raw=dict(a,deck=[w['cards'][i] for i in a['deck']])
        trace=dict(b,cs=[c[:2] for c in b['cs']])
        diff=[k for k in raw if raw[k]!=trace[k]]
        assert not diff,(x['seed'],b['entry_step'],[(k,str(raw[k])[:130],str(trace[k])[:130]) for k in diff])
def test(n):
    p=Trace();c=Counter();begin=time.perf_counter()
    for item in read(L1/'result.json')['parts'][:n]:
        gate()
        for world in obj(open_pin(item['source'])):
            for variant in world['arms'].values():
                w=variant['world']
                x=p.run(world['seed'],w['tape']);same(w,x)
                c['worlds']+=1
                for f in x['fights']:
                    c['fights']+=1;c[f['room']]+=1;c['C']+=len(f['cs'])
                    c['missing_ids']+=sum(len(b['enemies'])!=len(ids) for _,b,ids in f['cs'])
        print(item['part'],c,round(time.perf_counter()-begin,3),flush=True)
    p.close()
    put(X/f'accept/replay-{n}.json',dict(counts=c,first_parts=n,source=pin(AUD/'bound.json'),binary=pin(B)))
if __name__=='__main__':test(int(sys.argv[1]))
