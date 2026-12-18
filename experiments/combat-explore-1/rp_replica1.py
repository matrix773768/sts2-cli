"""Cold reverse-order deployment audit, no extra evaluation entries."""
from rp_ring1 import *
def main():
    phase='main';p=Z/phase
    f=read(p/'arena.json');order=load(read(p/'test.json')['slate'])
    by={arena.unique(v):r for v,r in zip(order,f['raw'],strict=True)}
    check=[]
    for room in TIERS:
        check.extend(sorted((v for v in order if v['room']==room),key=lambda v:key('reverse',room,v['seed']))[:4])
    assert len(check)==8
    refs=models(phase)
    answers,t=runpool([(phase,v,True) for v in check],battle,setup,(refs,),workers=4,batch=8,late=True)
    for x,r in zip(check,answers,strict=True):
        a,b=load(by[arena.unique(x)]),load(r)
        assert a['item']==b['item']==x and a['order']==b['order'][::-1] and a['issues']==b['issues']
        assert sorted(a['answers'])==sorted(b['answers'])==sorted(refs)
        for n,c in a['answers'].items():
            v=b['answers'][n];arena.equivalent(c,v)
            assert c['proof']==v['proof'] and c['lanes']==v['lanes']
            assert c['world']['audit_root_public']==v['world']['audit_root_public']
    print(stable(p/'reverse.json',dict(count=80,raw=answers,base=pin(p/'arena.json'),**t)))
if __name__=='__main__':main()
