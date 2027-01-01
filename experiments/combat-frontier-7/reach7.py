"""What would any pure reassignment of the frozen confirmation slots reach?
Match only through the first *physical* action difference with a fixed reference.
This measures influence, never counterfactual settlement or an optimal policy."""
from scores7 import *
def parse(s):return set(map(int,s.split('.')))if s else set()
def main():
    notes={(r['id'],r['step']):r for r in read('LATITUDE')}
    rows=[]
    for mode in ('T','P','Fast','Uniform','Gap'):
        paths=[r for r in read('PATH_Plan_'+mode)if r['cell']in HARD]
        for r in paths:
            k=(r['id'],r['fromStep']);item=notes.get(k)
            candidates=parse(r['covered'])
            express=item is not None and bool(parse(item['reachable']) & candidates)
            rank=item is not None and bool(parse(item['sameGate']) & candidates)
            reason=('noOption'if not candidates else'noContest'if item is None else'rank'if rank else'gate'if express else'fixed')
            assert not rank or express
            assert int(r['pick'])not in candidates
            rows.append(dict(id=k[0],against=mode,cell=r['cell'],root=k[1],step=r['step'],
                prefix=r['desired'],candidates=r['covered'],base=r['gain'],flip=r['flips'],
                matching=int(bool(candidates)),eligible=int(item is not None),category=reason,
                reachable=int(express),canByRank=int(rank),actual=int(r['pick'])))
        print(mode)
        all_=[r for r in rows if r['against']==mode]
        for subset in (all_,[r for r in all_ if int(r['base'])<0],[r for r in all_ if int(r['flip'])<0]):
            print(len(subset),sum(int(r['base'])for r in subset),Counter(r['category']for r in subset))
    table('REACH',rows)
if __name__=='__main__':main()
