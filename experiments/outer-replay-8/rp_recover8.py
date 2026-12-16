"""Exact repeat in a fresh worker of a technical failure. No replacement or alternate key."""
from rp_batch8 import *
if __name__=='__main__':
    g=sys.argv[1]
    for t in gettasks(g):
        dest,rec,miss=paths(t)
        if rec.exists() or miss.exists():continue
        partials=[x for x in sorted(dest.parent.glob('partial-*.json.gz')) if fast(x)['cfg']['task']==t]
        if not partials:continue
        if len(partials)>=2:
            d=fast(partials[-1])
            assert all(fast(f)['cfg']==config8(find(t['id']),t) for f in partials)
            assert 'C-end step=' in d['error'] and 'assertion `left == right` failed' in d['error']
            assert len({len(fast(f)['partial']) for f in partials})==1
            print(put5(miss,dict(cfg=sig(d['cfg']),reason='native C-end board disagreement',
                           attempts=[pin(x) for x in partials],partial=pin(partials[-1]),n=len(d['partial']))))
        else:
            print('unchanged attempt',t['id'],t['enemy'],flush=True)
            print(process(t),flush=True)
