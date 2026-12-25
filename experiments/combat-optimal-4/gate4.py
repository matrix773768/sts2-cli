"""Read the complete gate before allowing the two challenge cells."""
from tables4 import *
def gate(pop):
    for i,a in pop:
        p=curve(i,a)
        assert (p/'stop.json').exists(),(i,a)
        y=composed(i,a)[-1]
        assert not gap(y) and len(y['v'])==len(roots(i)),(i,a,y['t'])
        assert rv(i,a,y['t']).exists()and proof(i,a).exists(),('pending review',i,a)
        if a in g2:assert records(i,a).exists()
    for i,a in pop:force(i,a)
    for i,a in pop:
        doc=read(pathkey(i,a));v=read(proof(i,a))
        y=composed(i,a)[-1];r=read(rv(i,a,y['t']))
        assert doc['source']==hashfile(proof(i,a))and doc['graph_hash']==hashfile(K/doc['graph_file'])
        assert r['parent']==v['parent']==sha(raw(y))
        assert len(v['roots'])==len(doc['witness'])==len(r['v'])==len(roots(i))
        assert all(r['v'][k]==[l,l]and v['roots'][k]==l for k,(l,u,m)in y['v'].items())
        del v
def challenge():
    gate(cases())
    f=K/'check/Lplus.json'
    if not f.exists():put(f,dict(at=now(),n=len(cases()),roots=sum(len(roots(i))for i,a in cases()),review=source(K/'review'),verified=source(K/'forced')))
    print('L+ independently certified',now(),flush=True)
    from random4 import validate_cases
    trials=[(0,29),(0,30)]
    for i,a in trials:
        compute(i,a);process(i,a);certify(i,a)
    validate_cases(trials,'challenge')
    gate(trials)
if __name__=='__main__':challenge()
