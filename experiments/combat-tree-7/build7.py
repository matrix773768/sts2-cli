"""Append research-only requests to the frozen c build, leave ancestor targets and binaries untouched."""
from site7 import *
from build5 import compile5,once
def build(tag,version='core'):
    pins();guard();assert tag.isidentifier()
    src=R6/'build/c';d=OUT/'build'/tag;d.mkdir(parents=True,exist_ok=True)
    for n in ['definitions5.rs','facts5.rs','online5.rs']:save(d/n,(src/n).read_bytes())
    source=(src/'serve.rs').read_text('utf8')
    files=['proof7.rs'];queries='"band7"=>band7(&g,&mut x),'
    if version!='core':
        files+=['lower7.rs','decide7.rs','play7.rs']
        source=once(source,'let mut controller6=None;', 'let mut controller7=None;let mut controller6=None;')
        queries+='\n            "game7"=>game7(&g,initial,&net,&mut x),\n            "native7"=>native7(&g,initial,&net,&mut x,&mut controller7),'
    if version in ('patch','all','child','mix'):
        files+=['patch7.rs']
        queries+='\n            "patch7"=>patch7(&g,initial,&net,&mut x),'
    if version in ('all','child','mix'):
        files+=['supp7.rs']
        source=once(source,'    proofs:Proofs2,','    inline7:Inline7,proofs:Proofs2,')
        source=once(source,'            first:Instant::now(),data:setup(g,s,net,false),cfg,z:Watch2::default(),por:PorStats::default(),',
                    '            inline7:Inline7::default(),first:Instant::now(),data:setup(g,s,net,false),cfg,z:Watch2::default(),por:PorStats::default(),')
        source=once(source,'        let a=self.data.p.w.edges;let b=self.por.edges;let c=self.por.subsets;', '''        if self.cfg.flags>=65536{
            if let Some(f)=self.attempt7(id,root,false){
                let k=self.menus.len();self.menus.push(vec![Rate{f,b:0.}]);
                self.z.menus+=1;self.z.leaves+=1;self.states[id].rated=k;return Some(k)
            }
        }
        let a=self.data.p.w.edges;let b=self.por.edges;let c=self.por.subsets;''')
        source=once(source,'        self.z.leaves+=grades.len();','''        let grades=if self.cfg.flags>=65536 && grades.iter().all(|a|a.b>0.00001){
            if let Some(f)=self.attempt7(id,root,true){vec![Rate{f,b:0.}]}else{grades}
        }else{grades};
        self.z.leaves+=grades.len();''')
        source=once(source,'    fn safer(&mut self,id:usize,other:usize)->Option<usize>{','''    fn safer(&mut self,id:usize,other:usize)->Option<usize>{
        if (self.cfg.flags>>16)&8!=0{return self.guard7(id,other)}''')
        queries+='\n            "supp7"=>supp7(&g,initial,&net,&mut x),'
    if version=='mix':
        files+=['mix7.rs']
        source=once(source,'struct Run6{','struct Run6{echo7:(f64,u128),')
        source=once(source,'Self{core,lim,policy:None,requests:0,spent:0,retired:false}','Self{core,lim,policy:None,requests:0,spent:0,retired:false,echo7:(0.,0)}')
        source=once(source,'        let r=&q.nodes[0];let old=r.win;let mut lim=self.lim;',
                    '        let r=&q.nodes[0];self.echo7=(r.price(),start.elapsed().as_nanos());let old=r.win;let mut lim=self.lim;')
        source=once(source,'let mut controller7=None;', 'let mut controller7=None;let mut dual7=None;')
        queries+='\n            "mix7"=>mix7(&g,initial,&net,&mut x),\n            "native_mix7"=>native_mix7(&g,initial,&net,&mut x,&mut dual7),'
    if version in ('child','mix'):
        files+=['chance7.rs']
        source=once(source,'    inline7:Inline7,proofs:Proofs2,','    chance7:Chance7,inline7:Inline7,proofs:Proofs2,')
        source=once(source,'            inline7:Inline7::default(),first:','            chance7:Chance7::default(),inline7:Inline7::default(),first:')
        source=once(source,'            let src=self.safer(a.id,src)?;','''            if self.cfg.flags>>26!=0 && self.zero7(a,src,p)?{
                batch.push(Credit{law:a,source:a.id,link:NIL,init:0.});continue
            }
            let src=self.safer(a.id,src)?;''')
    for n in files:save(d/n,(HOME/n).read_bytes())
    source=once(source,'pub(super) fn execute(){','\n'.join((d/f).read_text('utf8')for f in files)+'\npub(super) fn execute(){')
    if version in ('child','mix'):
        source=once(source,'        let f=q.commit();let orig=tick.elapsed().as_nanos();','''        let f=q.commit();let orig=tick.elapsed().as_nanos();
        if cfg.flags>>26!=0{q.report7(step)}''')
    source=once(source,'"game6"=>execute6',queries+'\n            "game6"=>execute6')
    if (d/'serve.rs').exists():assert (d/'serve.rs').read_bytes()==source.encode()
    else:save(d/'serve.rs',source.encode())
    assert not (d/'meta.json').exists()
    at=elapsed()
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    meta=dict(tag=tag,version=version,cmd=cmd,sha=digest(d/'serve.exe'),lib=digest(LIB),parent=digest(src/'serve.rs'),
         new={f:digest(d/f)for f in files},source=digest(d/'serve.rs'),seconds=elapsed()-at)
    save(d/'meta.json',meta)
    print('built',tag,meta['seconds'],meta['sha'])
if __name__=='__main__':build(*sys.argv[1:])
