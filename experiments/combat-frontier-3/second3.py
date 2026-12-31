"""Build two prespecified fixes from the unmodified pilot."""
from assemble3 import *
def patch(body,x,y):
    assert body.count(x)==1,x
    return body.replace(x,y)
def variant(tag):
    mod=(X/'native3.rs').read_text('utf8')
    proj=(X/'project.rs').read_text('utf8')
    mod=patch(mod,'death{30.}','death{5000.}')
    if tag!='risk':
        mod=patch(mod,'cols:usize,common','cols:usize,erase:bool,proof:bool,common')
        mod=patch(mod,'cols:par','proof:q["proof"]==true,erase:q["erase"]==true,cols:par')
        mod=patch(mod,'if let Some(&p)=self.memo.get(&key)','if let Some(&p)=self.memo.get(&key).filter(|_|!self.cfg.proof)')
        mod=patch(mod,'Frame,layer:u8','Frame,layer:u8, prior:Option<Board>')
        mod=patch(mod,'same,layer:0','same,layer:0,prior:None')
        mod=patch(mod,'g,layer:s.layer+1','g,layer:s.layer+1,prior:prior')
        mod=patch(mod,'if next.unwrap().turn!=b.turn{self.t.renewal+=1}', '''let prior=if next.unwrap().turn!=b.turn{
                    self.t.renewal+=1;Some(b.clone())
                }else{s.prior.clone()};''')
        mod=patch(mod,'x.push(s.layer);','if let Some(u)=&s.prior{x.extend(serde_json::to_vec(u).unwrap())}x.push(s.layer);')
        mod=patch(mod,'project::forecast(b,self.anchor,&self.cfg)','project::forecast(b,self.anchor,&self.cfg,s.prior.as_ref())')
        mod=patch(mod,'"joint":v.front','"joint":v.front,"finish":v.finish,"prices":v.prices,"column":v.column,"forecast_turn":self.anchor.turn+1')
        proj=proj[:proj.index('fn tail(')]+(X/'align.rs').read_text('utf8')
        proj=patch(proj,'let pressure=0.65*nominal+0.35*if due==0{nominal*1.25}else{due as f64};','let pressure=nominal;')
    code=inspect.getsource(assemble)
    code=patch(code,"(X/'native3.rs').read_text('utf8')","mod")
    code=patch(code,'else f.read_bytes()',"""else proj.encode() if f.name=='project.rs' else f.read_bytes()""")
    code=patch(code,'source,body=body','source,body=body,proj=proj')
    env=dict(globals(),mod=mod,proj=proj);exec(code,env);env['assemble'](tag)
if __name__=='__main__':variant(sys.argv[1])
