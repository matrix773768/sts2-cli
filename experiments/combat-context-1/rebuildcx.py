"""Read-only recovery of binding and state identity on a small diagnosis panel."""
from nativecx import *
from fixedcx import locked
import runpy,compile2
once=compile2.once
REBUILD=r"""
pub fn recovery(group:&[(f64,f64,f64,f64,Position)])->V{
    let mut matched=vec![];
    let mut menus=vec![];
    for (j,x)in group.iter().enumerate(){
        let y=&x.4;
        // Compare full projected states plus binding history and accumulated cost.
        let leader=group[..=j].iter().position(|z|
           z.4.spent==y.spent&&z.4.borrowed==y.borrowed&&z.4.s==y.s).unwrap();
        matched.push(leader);
        if y.s.is_over{menus.push(json!(null));continue}
        let mut p=y.clone();p.spent=0.;
        let mut store=Store::new(p.clone(),false,false,false);
        let mut records=vec![];
        for f in store.prices(0,false).unwrap(){
            let a=&store.fronts[f];
            let mut cur=p.clone();
            let mut path=vec![];
            for (step,&index)in a.seq.iter().enumerate(){
                let ops=menu(&cur.s);
                let op=&ops[index];
                let b=board(&cur.s);let (name,target)=entry(&b,op.run);
                let fee=if let Action::PlayCard{hand_idx,..}=op.run{Some(b.hand[hand_idx].cost)}else{None};
                let z=edge(&mut Work::default(),&cur,op,None,0.).unwrap();
                path.push(json!([index,name,target,fee,b.energy,b.block,z.stop,z.law.due]));
                if step+1<a.seq.len(){assert!(z.stop.is_none()&&!z.pos.s.is_over&&!z.pos.s.pending_choice.is_some())}
                cur=z.pos;
            }
            records.push(json!([a.seq,a.base,path]));
        }
        menus.push(json!([pub_ss(&p),records]));
    }
    json!({"same":matched,"bindings":menus})
}
"""
ISOLATE=r"""
 fn solo_cx(&self,mut pos:crate::kernel9::Position,inspect:bool,fuel:u64,j:usize)->serde_json::Value{
    use serde_json::json;
    pos.spent=0.;
    let t=Instant::now();
    let pool=Store::new(pos,inspect,false,false);
    let s=handle12(&pool,0);
    let mut cfg=self.cfg;cfg.depth=4;cfg.fuel=0;
    let mut child=Search2::blank(self.data.p.game,s,self.data.net,cfg);
    child.pool12=Some(pool);
    let i=child.intern(s);
    let k=child.price_list(i,false).unwrap();
    child.push(i,k,0,1.,(NIL,0),0);
    let root=&mut child.nodes[0];
    let selected=root.acts.remove(j);
    let seq=child.pool12.as_ref().unwrap().fronts[selected.f.path as usize].seq.clone();
    let base=selected.b/1000.;
    root.acts.clear();root.acts.push(selected);root.select(false);
    let requested=root.acts[0].need();
    if requested{child.expand(0,0).unwrap();}
    let once=child.nodes[0].price()/1000.;
    let charged=child.z.fuel;
    if fuel>charged{child.stop=fuel;child.allocate();}
    json!([seq,base,requested,once,charged,child.nodes[0].price()/1000.,
        child.z.fuel,child.z.commits,child.nodes.len(),t.elapsed().as_nanos()])
 }
"""
def build(tag):
    locked()
    root=ss.OUT/'bin/grid2'
    v={k:(root/k).read_text('utf8')for k in historical('bin/grid2/pin.json')['generated']}
    v['wide12.rs']+='\n'+REBUILD
    v['math12.rs']=once(v['math12.rs'],'let rows=group.into_iter().map(|(l,h,p,r,y)|{','let audit=crate::wide12::recovery(&group);\n    let rows=group.into_iter().map(|(l,h,p,r,y)|{')
    header=' fn grid_ss(&self)->serde_json::Value{'
    v['math12.rs']=once(v['math12.rs'],header,ISOLATE+header)
    v['math12.rs']=once(v['math12.rs'],'let rows=group.into_iter().map(|(l,h,p,r,y)|{',
         'let mut solo=vec![];\n        let rows=group.into_iter().map(|(l,h,p,r,y)|{')
    old='let mut ans=self.cell_ss(y.clone(),w.inspect,fuel);'
    v['math12.rs']=once(v['math12.rs'],old,old+'''
            let n=ans["menu"].as_array().map_or(0,Vec::len);
            solo.push((0..n).map(|j|self.solo_cx(y.clone(),false,fuel,j)).collect::<Vec<_>>());''')
    v['math12.rs']=once(v['math12.rs'],'arms.push(json!({"j":i,"path":&f.seq','arms.push(json!({"audit":audit,"solo":solo,"j":i,"path":&f.seq')
    runpy.run_path(str(HOME/'builder.py'))['build'](tag,v)
def run(tag,lane,total):
    locked()
    import csv
    cases=[x['key']for x in csv.DictReader((DOC/'DECISIVE.csv').open(encoding='utf8'))]
    cases+=['w0751Boss-1','w0592Boss-0','w0582Weak-0','w1112Boss-2']
    with conf(6415,SS1_GRID=48,SS1_REF=14500),closing(Client(tag))as host:
        for i,key in enumerate(cases):
            if i%int(total)!=int(lane):continue
            path='bindings/'+key+'.gz'
            if (OUT/path).exists():continue
            group='e'if key.startswith('w111')else 'h'
            r=pos(group,key);x=source(group,key)
            y=ask(host,r,audit_salt=1078)
            a=y['s']['arms'];b=x['data']['arms']
            count=Counter();proof=[]
            for j,(left,right)in enumerate(zip(a,b,strict=True)):
                assert left['path']==right['path'] and left['full']==right['full']
                labels=left['audit'];labels['solo']=left['solo']
                assert len(labels['solo'])==len(left['rows'])
                count['arms']+=1;count['classes']+=len(set(labels['same']))
                for l,(u,v)in enumerate(zip(left['rows'],right['rows'],strict=True)):
                    count['rows']+=1
                    assert u[:4]==v[:4]
                    assert all(v[-1][k]==a for k,a in u[-1].items()if k not in ('times','work'))
                    actions=labels['solo'][l]
                    if u[-1]['end']:
                        assert not actions
                        continue
                    z=labels['bindings'][l]
                    assert z[0]==u[-1]['pub']
                    assert len(actions)==len(z[1])
                    for k,(r1,r2)in enumerate(zip(z[1],u[-1]['menu'],strict=True)):
                        assert r1[0]==r2[0] and abs(r1[1]-r2[2])<1.e-8
                        assert actions[k][0]==r2[0] and abs(actions[k][1]-r2[2])<1.e-8
                        count['fragments']+=1
                    cls=labels['same'][l]
                    assert z==labels['bindings'][cls]
                if group=='h':
                    orders=get('orders/h.gz')[key]
                    for arm,_,_,_,s,t in orders:
                        if arm!=j:continue
                        assert not {labels['same'][i]for i in s}&{labels['same'][i]for i in t}
                        count['orders']+=1
                proof.append(labels)
            save(path,orjson.dumps(dict(key=key,n=count,tag=tag,arms=proof,ns=y['wall'],budget=y['s']['ref'])))
            info(key,count)
def summary():
    import csv
    rows=[];cases=[];solo=[]
    for q in csv.DictReader((DOC/'DECISIVE.csv').open(encoding='utf8')):
        a=get('bindings/'+q['key']+'.gz')
        z=a['arms'][int(q['side'])]['bindings'][int(q['i'])][1]
        for i,p in enumerate(z):
            cases.append(dict(key=q['key'],slot=i,bindings='.'.join(map(str,p[0])),public=json.dumps(p[2],separators=(',',':'))))
    for f in sorted((OUT/'bindings').glob('*.gz')):
        x=read(f);rows.append(dict(key=x['key'],ms=x['ns']/1e6,**{k:x['n'].get(k,0)for k in ['arms','classes','rows','fragments','orders']}))
        root=source('e'if x['key'].startswith('w111')else 'h',x['key'])['data']['arms']
        for j,arm in enumerate(x['arms']):
            for i,actions in enumerate(arm['solo']):
                if not actions:continue
                u=root[j]['rows'][i][-1]
                best=min(range(len(actions)),key=lambda k:actions[k][5])
                for k,(seq,base,opened,one,charged,deep,used,commits,nodes,ns)in enumerate(actions):
                    solo.append(dict(key=x['key'],side=j,i=i,slot=k,seq='.'.join(map(str,seq)),
                       first=u['first'],shared=u['chosen'],solo=best,base=base,bill=u['bills'][k],opened=int(opened),
                       once=one,charged=charged,deep=deep,budget=x['budget'],used=used,commits=commits,nodes=nodes,ms=ns/1e6))
    export('REBUILD.csv',rows);export('BINDINGS.csv',cases);export('SOLO.csv',solo)
    info(len(rows),sum(q['fragments']for q in rows),sum(q['orders']for q in rows))
if __name__=='__main__':
    op=sys.argv[1]
    if op=='build':build(sys.argv[2])
    elif op=='run':lanes(3,'part',sys.argv[2])
    elif op=='part':run(*sys.argv[2:])
    else:summary()
