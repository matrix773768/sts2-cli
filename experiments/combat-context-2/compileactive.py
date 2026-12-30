from activeenv import *
import buildro,compile2
build=bind(compile2.build)
once=compile2.once
def mod():
    feature=(cx.HOME/'feature.rs').read_text('utf8')
    net=(cx.HOME/'network.rs').read_text('utf8').split('pub fn predict(')[0]
    net=once(net,'x:&[f64])->f64','x:&[f64])->[f64;2]')
    net=once(net,'u[0]as f64*10.', '[f64::from(u[0]*10.),f64::from(u[1]*10.)]')
    return 'mod context {\n'+feature+'\n'+net+(HOME/'heads.rs').read_text('utf8')+'\n}\n'
def setup():
    files=buildro.source();w=files['wide12.rs']
    w=once(w,'let mut last=0.;let mut residual=0.;','''let mut last=0.;let mut residual=0.;
    let keep=crate::math12::solver::opt_d("CTX2_MODE",0)>0;
    let mut left_over=vec![];''')
    w=once(w,'residual+=row.p-row.real;last=next;','''if keep{
            if hits[i].0>last{left_over.push((last,hits[i].0,i))}
            if hits[i].1<next{left_over.push((hits[i].1,next,i))}
        }
        residual+=row.p-row.real;last=next;''')
    w=once(w,'if self.trace{self.laws.push(json!([idx,trace,residual,out.iter()', '''if keep && residual>1e-10 && out.iter().all(|c|c.p>0.){
        self.gaps.insert(idx,left_over);
    }
    if self.trace{self.laws.push(json!([idx,trace,residual,out.iter()''')
    files['wide12.rs']=w+'\n'+(ss.HOME/'public.rs').read_text('utf8')
    x=files['math12.rs']
    token=(cx.HOME/'apply.rs').read_text('utf8').split(' fn apply_cx(')[0]+'}\n'
    x=once(x,'pub(super) fn execute(){',mod()+token+(HOME/'active.rs').read_text('utf8')+'\npub(super) fn execute(){')
    x=once(x,'self.z.open_cost=self.z.fuel;\n        while self.can().is_some(){','''self.z.open_cost=self.z.fuel;
        let cx_mode=if self.pool12.is_some(){opt_d("CTX2_MODE",0)}else{0};
        let cx_cut=self.z.fuel+self.stop.saturating_sub(self.z.fuel)*opt_d("CTX2_CUT",48).min(98)/100;
        let mut cx_done=false;
        while self.can().is_some(){
            if cx_mode>0&&!cx_done&&self.z.fuel>=cx_cut{
                cx_done=true;
                if !self.cx_order(&mut q,cx_mode){break}
                if self.can().is_none(){break}
            }''')
    files['math12.rs']=x
    return files
if __name__=='__main__':build(sys.argv[1],setup())
