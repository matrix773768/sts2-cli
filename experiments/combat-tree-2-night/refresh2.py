"""Counterexample to a projection without pet HP. Exact public filter only."""
from ferryhard import *
from fractions import Fraction
def probe(tag='v34',k='4_10',a='J58'):
    w=projector()
    prev=get(f'winter/{k}-{a}.gz')
    assert not prev['ok']and 'wire8.601'in prev['error']
    rec=fresh()[k]
    last=prev['steps'][-1];nf=last['frame'];s=tuple(last['s'])
    assert nf['pet']and s[79]==1 and last['a']==0
    with observe(tag)as u:
        g=gate26(rec['frame']|prev['facts'])
        assert 'Wuppy'in g.rel
        c,_,_,d,rows=u.step(g,s,0)
        assert c==0
        candidates=Counter()
        for n,y in rows:
            if y[27]:continue
            assert u.menu(g,y)==[0]
            cost,_,_,den,opts=u.step(g,y,0)
            for q,z in opts:
                if z[123]!=nf['board']['hp'] or cost+z[138]!=0:continue
                try:w.project8(g,z,nf['board'])
                except AssertionError:continue
                candidates[z]+=Fraction(n*q,d*den)
        assert len(candidates)==2
        print([(z[171],p)for z,p in candidates.items()])
        p,t=candidates.keys()
        print([i for i in range(387)if p[i]!=t[i]])
        z,b,n,d=visible(g,s,0,u,s[123],nf)
        assert candidates[z]==Fraction(n,d)and z[171]==nf['pet']
        assert [i for i in range(387)if p[i]!=t[i]]==[171]
        print(nf['pet'],n,d)
        save(f'{tag}/aligned.json',dict(ids=[dict(s=z,n=p.numerator,d=p.denominator)for z,p in candidates.items()],
            found=nf['pet'],n=n,d=d,record=pin(OUT/f'winter/{k}-{a}.gz')))
    shadow(k,a,'joint-fix',tag)
    v=get(f'joint-fix/{k}-{a}.gz')
    assert v['steps'][:len(prev['steps'])-1]==prev['steps'][:-1]
    assert v['steps'][len(prev['steps'])-1]['frame']==nf
    print('complete',v['won'],v['paid'],len(v['steps']))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
