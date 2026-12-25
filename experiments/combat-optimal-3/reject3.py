"""Corrupt copies of a real finite witness and its input checks, in memory only."""
import reader3 as rd
from reader3 import *
from unittest.mock import patch

def main():
    assert __debug__
    a=19
    doc=read(file(0,a))
    vals=read(review(0,a))['reader']['v']
    check_graph(doc,vals)
    def reject(name,run):
        try:run()
        except (AssertionError,KeyError):
            print('rejected',name,flush=True)
            return
        raise AssertionError(name)
    g=state(0,[59])
    key=next(j for j,row in enumerate(doc['graph'])if tuple(row[1])==g and hand(row[3])=='SDBPR' and row[4]==3)
    row=doc['graph'][key]
    assert row[6]==['R']
    def changed(r,second=None):
        b=dict(doc,graph=doc['graph'][:]);b['graph'][key]=r
        if second:b['graph'].append(second)
        check_graph(b,vals)
    # An instruction chosen by looking at the unseen draw is not an action
    # at the common public node. Neither splitting it nor extending across
    # the observation can be represented in an accepted witness.
    other=row[:];other[6]=['B0','R']
    reject('two choices using one pre-draw key',lambda:changed(row,other))
    bad=row[:];bad[6]=['R','B0','E']
    reject('commit continuation through a reveal',lambda:changed(bad))
    def altered(kind):
        fired=[]
        def mutant(*args):
            c,ys,n,z=boundary(*args)
            if not fired and len(ys)>1 and not ys[0][0]:
                fired.append(1)
                if kind=='weight':n+=1
                elif kind=='missing':ys=ys[:-1]
                elif kind=='bag':
                    child=list(ys[0]);child[2]=deck(a)
                    ys=[tuple(child)]+ys[1:]
            return c,ys,n,z
        with patch.object(rd,'boundary',mutant):
            check_graph(doc,vals)
    for k in ('weight','missing','bag'):reject(k,lambda:altered(k))
    for b in [25,27]:
        d=read(file(0,b))
        v=read(review(0,b))['reader']['v']
        rebuilt=[];touched=0
        for line in d['graph']:
            q=line[:];y=q[1][:]
            if y[-1]==(6 if b==25 else 2):
                y[-1]//=2;touched+=1
            q[1]=y;rebuilt.append(q)
        assert touched
        reject('collapse two spent cards '+str(b),lambda:check_graph(dict(d,graph=rebuilt),v))
    finite=read(file(4,22))['layers'][-1]
    assert not ok(finite) and all(0<F(u)-F(l)<F(1,10**12) for l,u,m in finite['v'].values())
    print('nonzero interval retained',finite['t'])
if __name__=='__main__':main()
