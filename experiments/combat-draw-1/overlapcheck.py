"""Diagnostics only. Never memoize an action value, ranking or child."""
from lock import *
from probe import check
import second
from build9 import once
def build(tag):
    v=second.make()
    v['draw.rs']=once(v['draw.rs'],'pub flags:u32,','''pub flags:u32,
 pub full:Vec<(Position,usize,usize)>,
 pub inputs:HashMap<(Vec<(u32,u32)>,u64,u32,u32), (usize,usize,(u64,u64))>,''')
    v['e58.rs']=once(v['e58.rs'],'let initial=menu(&p.s);','''let prior=w.share.full.iter().find(|(z,level,_)|z.spent==p.spent&&z.borrowed==p.borrowed&&*level==depth&&z.s==p.s).map(|v|v.2);
 w.share.probe.push(json!(["node",depth,branch,prior,p.s.turn_number(),reach]));
 if prior.is_none(){w.share.full.push((p.clone(),depth,branch));}
 let initial=menu(&p.s);''')
    v['pages.rs']=once(v['pages.rs'],'self.n[25]+=1;', '''self.n[25]+=1;
        if *item.fact!=card(s,u){self.n[29]+=1;}
        if item.cost!=cost{self.n[30]+=1;}''')
    v['nn9.rs']=once(v['nn9.rs'],'assert!(p.is_finite()&&a.is_finite());(p as f64,a as f64)','''assert!(p.is_finite()&&a.is_finite());
    let id=(r.rows.iter().map(|(k,v)|(*k,v.to_bits())).collect::<Vec<_>>(),r.flags,r.holes,r.defs);
    let bits=((p as f64).to_bits(),(a as f64).to_bits());
    let prior=pool.inputs.get(&id).copied();
    if let Some((_,_,b))=prior{assert_eq!(bits,b)}else{pool.inputs.insert(id,(pool.seen,pool.lane,bits));}
    pool.probe.push(json!(["network",pool.seen,pool.lane,prior.map(|v|(v.0,v.1))]));
    (p as f64,a as f64)''')
    second.compile_bin(tag,v)
def run(tag):
    seal=locked();rootsum=[]
    with closing(Host(tag))as h:
        for r,q in roots('confirm'):
            k='repeats/'+r['key']+'.gz'
            if (OUT/k).is_file():v=get(k)
            else:
                x=h.ask(**q,once=True,draw=769,trace=True)
                b=get('held/'+r['key']+'.gz')['arms']['archive']
                check(x,b,r['key'])
                v=dict(lock=seal,z=x['s']['reuse'],menus=x['s']['work']['menus'],net=x['s']['work']['net'])
                save(k,orjson.dumps(v))
            assert v['lock']==seal
            f=v['z'][0];z=v['z'][-1]
            m=[a for a in z if a[0]=='node'];a=[p for p in z if p[0]=='network']
            assert len(m)==v['menus']and len(a)==v['net']
            rootsum.append(dict(key=r['key'],stage=r['stage'],cell=r['cell'],menus=len(m),exact=sum(p[3]!=None for p in m),
                cross=sum(p[3]!=None and p[3]!=p[2]for p in m),late=sum(p[4]>m[0][4]for p in m),net=len(a),
                identical=sum(p[3]!=None for p in a),other_node=sum(p[3]!=None and p[3][0]!=p[1]for p in a),
                other_branch=sum(p[3]!=None and p[3][1]!=p[2]for p in a),reuse=f[1],prefix=f[14],
                invalid=f[25],stale_card=f[29],wrong_cost=f[30]))
    export('REPEATS.csv',rootsum)
    info({k:sum(x[k]for x in rootsum)for k in list(rootsum[0])[3:]})
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    else:run(sys.argv[2])
