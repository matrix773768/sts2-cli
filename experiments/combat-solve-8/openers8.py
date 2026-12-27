"""Inspect already visible rewards in the opening hand and lifetime-bound modifiers."""
from scope8 import *
def run():
    preflight();bind8()
    q=read(Z/'scan/q18.gz')['rows']
    allowed={v['rank']for v in read(Z/'census.gz')if not v['hold']}
    rows=[];c=Counter()
    for (r,f),t in zip(frames(),q,strict=True):
        if r['rank']not in allowed:continue
        b=f['board']
        if 'VexingPuzzlebox'in r['rels']:
            m=[v for v in b['hand']if v['cost_modifiers']==[[0,13]]]
            for v in m:c[v['kind']]+=1
            rows.append(dict(rank=r['rank'],free=m,bars=t['blocks'],energy=b['energy'],turn=b['turn'],clean=len(math5.keys(b))-len(f['deck'])))
            print(r['rank'],[v['kind']for v in m],','.join(t['blocks'])[:75])
    save('openers.gz',rows);print(c)
if __name__=='__main__':run()
