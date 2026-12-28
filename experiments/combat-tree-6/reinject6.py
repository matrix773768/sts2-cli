"""Test-only rebuild. Compute absolute expectations from paid terms and installed child values."""
from verify6 import *
from compile6 import compile5,once
def build():
    z=lock();guard()
    d=OUT/'build/d';d.mkdir(parents=True)
    b=OUT/'build/b';assert digest(b/'serve.rs')==z['engine']['source']
    for n in ['definitions5.rs','facts5.rs','online5.rs']:save(d/n,(b/n).read_bytes())
    src=(b/'serve.rs').read_text('utf8')
    lo=src.index('    let mut quotes:Vec<f64>=r.acts.iter().map(|a|a.v).collect();',src.index('fn inject6('))
    hi=src.index('    (quotes,info)',lo)
    # Recursive traversal from selected roots, rather than reverse index order.
    src=src[:lo]+'''    fn read(q:&Search2,i:usize,j:usize,idx:&HashMap<usize,Atom6>,info:&mut Info6)->f64{
        let edge=&q.nodes[i].acts[j];
        if !edge.open(){return edge.v}
        let mut quote=f64::from(edge.f.spent)*1000.;
        let mut original=quote;
        let mut mass=0.;
        for event in &edge.kids{
            let p=event.law.p;
            let fee=event.law.t.via;
            let mut y=if event.link==NIL{event.init}else{
                let child=&q.nodes[event.link];
                let mut ymin=f64::INFINITY;
                for k in 0..child.acts.len(){
                    let b=read(q,event.link,k,idx,info);
                    if b<ymin{ymin=b}
                }
                ymin
            };
            if let Some(a)=idx.get(&event.law.id){
                let old=y;
                let l=a.lo as f64/UNIT6 as f64*1000.;
                if y<l{y=l}
                if a.hi!=TOP6{
                    let h=a.hi as f64/UNIT6 as f64*1000.;
                    if y>h{y=h}
                }
                info.edges+=1;
                if (old-y).abs()>1e-7{info.changed+=1;if i>0{info.deep+=1}}
            }
            quote+=p*(fee+y);
            original+=p*(fee+q.value(event));
            mass+=p;
        }
        assert!((mass-1.).abs()<1e-8 && (original-edge.v).abs()<1e-6);
        quote
    }
    let mut quotes=Vec::new();
    for j in 0..r.acts.len(){
        quotes.push(if wanted[j]{read(q,0,j,&idx,&mut info)}else{r.acts[j].v})
    }
    info.net=scaled_t(quotes.iter().copied().fold(f64::INFINITY,f64::min)-r.price());
'''+src[hi:]
    save(d/'serve.rs',src.encode())
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    save(d/'meta.json',dict(cmd=cmd,sha=digest(d/'serve.exe'),lib=digest(LIB),parent=digest(b/'serve.rs'),
        source=digest(d/'serve.rs'),script=digest(HOME/'reinject6.py'),purpose='test only. No changes to original results.'))
def review():
    lock();rows=get('pool.gz');obs=[]
    for pos in range(512):
        q=get(f'math/{pos}.gz')
        for name,v in q['games'].items():
            if name not in ('E-T','E-H'):continue
            for j in v.get('J',[]):
                # All heuristic changes, plus every case where a correction moved the root.
                if j[4]==3 or j[26]!=0:obs.append((pos,name,j))
    def worker(i):
        checks=[]
        with serve('d')as p,old.serve('v35p')as tr:
            for pos,name,j in obs[i::4]:
                q=get(f'math/{pos}.gz');r=rows[q['i']];x=PROGRAM[name[-1]]
                v=q['games'][name];s=prior.replay(tr,r,q['key'],v)[j[0]]
                alt=game(p,r,1123,x,'E',1,s)
                k=alt['J'][0];t=alt['T'][0]
                assert k[2:26]==j[2:26] and t[1:8]==v['T'][j[0]][1:8]
                pairs=[(k[h],j[h])for h in range(26,30)]
                a=[u for u in v['A6']if u[0]==j[0]]
                for u,g in zip(a,alt['A6'],strict=True):
                    assert u[1:6]==g[1:6]and u[7:]==g[7:]
                    pairs.append((u[6],g[6]))
                diff=max(abs(u-w)for u,w in pairs)
                assert diff<=1
                checks.append([pos,name,j[0],j[4],len(pairs),diff,j[23],j[24],j[25]])
        return checks
    with ThreadPoolExecutor(4)as pool:records=sum(pool.map(worker,range(4)),[])
    d=dict(roots=len(records),changed=sum(r[3]==3 for r in records),numbers=sum(r[4]for r in records),error=max(r[5]for r in records),
        weighted=sum(r[6]for r in records),clips=sum(r[7]for r in records),deep=sum(r[8]for r in records))
    assert d['changed']==14
    save('checks/reinject.gz',dict(stats=d,rows=sorted(records)));print(d)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
