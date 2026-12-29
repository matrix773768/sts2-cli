"""Untimed observability, no change of selections. Map counters to committed children."""
from lock import *
from probe import check
import second
from build9 import once
def build(tag):
    v=second.make();s=v['e58.rs']
    s=once(s,'let initial=menu(&p.s);','let n0=w.share.n;let initial=menu(&p.s);')
    s=once(s,'x.select();Ok(x)','''x.select();
 let delta:Vec<_>=w.share.n.iter().zip(n0).map(|(a,b)|*a-b).collect();
 w.share.probe.push(json!([delta,parent,reach]));
 Ok(x)''')
    # One additional entry per attempt (including deterministic boundaries and rollbacks).
    s=once(s,'let z=draw::event','let hits=self.w.share.n[19];let z=draw::event')
    s=once(s,'let lo=z.law.lo;', '''self.w.share.probe.push(json!([i,j,k0+news.len(),lane,z.law.choices,z.law.draw,z.law.due,self.w.share.n[19]>hits]));
   let lo=z.law.lo;''')
    v['e58.rs']=s
    second.compile_bin(tag,v)
def replay(tag):
    seal=locked()
    with closing(Host(tag))as h:
        for r,q in roots('confirm'):
            k='witness/'+r['key']+'.gz'
            if (OUT/k).exists():assert get(k)['lock']==seal;continue
            b=get('held/'+r['key']+'.gz')['arms']['archive']
            x=h.ask(**q,once=True,trace=True,draw=835|16|32,inspect=True)
            check(x,b,r['key'])
            s=x['s'];records=s['reuse'][-1];nodes=s['trace']
            items=[v for v in records if len(v)==3]
            assert len(items)==s['work']['menus'] and len(items)>=len(nodes)
            for i,v in enumerate(nodes):
                c,(a,j,m),p=items[i]
                assert p==v[2]
                if i:assert nodes[a][5][j][5][m][2]==i
            save(k,orjson.dumps(dict(lock=seal,probes=records)))
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    else:replay(sys.argv[2])
