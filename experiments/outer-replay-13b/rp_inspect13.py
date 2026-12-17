"""Independent complete second read of already FULL-verified RP13B shards."""
from lab13b import *
from rp_native12 import files,done,KEYS
from rp_second12 import inspect,dest
from concurrent.futures import ProcessPoolExecutor
import check12 as raw
import gc,itertools
def bind():
    assert str(JOB).endswith(str(Path('outer-replay-13b/main')))
    raw.ROOT=JOB
    raw.family.cache_clear()
    gc.disable()
def registered(groups):
    old=raw.load('design/prior.json.gz')
    engines=set(old['keys']);actors=set(old['actors'])
    actors.update(t['seed'] for t in read(PLAN)['canon'])
    result=[]
    for g in groups:
        panel=raw.load(f'design/{g}-questions.json.gz')
        assert panel['prior']==[pin(files(r['phase'])) for r in result] and panel['registry']==pin(KEYS)
        assert panel['policy']==sha(POLICY)==POLICY13 and panel['hardware']==sha(JOB/'stage8b/backend.json')
        assert all(open_pin(r) for r in panel['anchors'])
        lookup={(q['id'],q['enemy'],q['k']):(q['key'],q['actor']) for q in panel['keys']}
        assert len(lookup)==len(panel['keys'])
        for h,a in lookup.values():
            assert h not in engines and a not in actors
            engines.add(h);actors.add(a)
        sequences={};used=set()
        expected=1 if g in ('K1','PN') else 4
        depth=3 if g in ('TA','TB','PT') else 1
        for t in panel['tasks']:
            assert t['g']==g and t['n']==expected and t['arms']=='N'
            assert t['tag'].startswith(f"rp13b/{g}/{t['id']}/")
            for i in range(t['n']):
                k,a=raw.keys(t,i)
                key=t['id'],t['enemy'],i
                assert (str(k),a)==lookup[key]
                used.add(key)
            sequences.setdefault((t['id'],t['enemy']),[]).extend(t['moves'])
        assert used==set(lookup) and len(sequences)==len(panel['questions'])
        for q in panel['questions']:
            assert sequences[q['id'],q['enemy']]==[list(p) for p in itertools.product(range(4),repeat=depth)]
            u=raw.root(q['id'])
            assert raw.digest(u)==q['digest'] and u['seed']==q['seed'] and len(u['native'])==4**depth
        b=raw.load(done(g))
        a=raw.load(dest(g))
        assert a['source']==pin(done(g)) and b['lock']==pin(files(g)) and b['complete']
        assert len(b['refs'])==len(a['results'])==len(panel['tasks'])
        result.append(dict(phase=g,locked=pin(files(g)),seen=pin(done(g)),audit=pin(dest(g)),
            keys=len(lookup),questions=len(sequences),shards=len(panel['tasks']),bumped=panel['bumped'],**a['meta']))
    return result
def run(groups,n):
    bind()
    expected=read(RULE)['phases']
    assert groups==expected[:len(groups)]
    with ProcessPoolExecutor(n,initializer=bind) as pool:
        for g in groups:inspect(g,pool)
    result=registered(groups)
    print('registered',len(result),sum(r['keys'] for r in result),flush=True)
    f=JOB/'second'/('coverage-'+groups[-1]+'.json')
    if not f.exists():put5(f,result)
    assert fast(f)==result
if __name__=='__main__':
    run(sys.argv[2:],int(sys.argv[1]))
