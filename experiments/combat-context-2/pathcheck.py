"""Decode local execution ids for the reader only. Never take the reveal edge."""
from hostactive import *
from lockactive import locked
import re
def decode():
    locked()
    with closing(api.pv.g.Probe('g3'))as live:
        for group in ('medium','trial'):
            for t in get(group+'-bound.json')['items']:
                if not t['ids']:continue
                path=f"bindings/{group}/{t['key']}.gz"
                if (OUT/path).exists():continue
                q=message(t['r'])
                res={};start=None
                for j in t['ids']:
                    moves=t['menu'][j];labels=[]
                    # The last action can reveal hidden information. It is
                    # decoded from its legal menu but never passed to g3.
                    trace=live(**q,actions=moves[:-1],init=True)
                    assert len(trace)==len(moves)
                    if start is None:start=trace[0]
                    assert trace[0]==start
                    for ix,(code,a)in enumerate(zip(moves,trace)):
                        op=a['detail'][code]
                        assert 0<=code<len(a['detail'])
                        if ix:assert a['index']==moves[ix-1]
                        labels.append(dict(code=code,op=op,visible=a['board'],prefix_hash=sha(raw(moves[:ix]))))
                    res[str(j)]=labels
                save(path,orjson.dumps(dict(labels=res,raw=t['input'],entry=t['r']['prefix'],bindings=t['bindings'])))
                info(group,t['key'],len(t['ids']))
if __name__=='__main__':decode()
