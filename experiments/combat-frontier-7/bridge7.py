"""Generate an alternative cost profile for simulated turns only. Prior search unchanged."""
from hub7 import *
import build7
from build_f6 import once
prior=build7.transform
def patch(path,v):
    raw=prior(path,v)
    if path=='src/bin/combo.rs':
        s=raw.decode()
        start='pub(super) fn solve(v:View,stage:usize,path:&[usize])->Vec<usize>{'
        s=once(s,start,'''include!("economy7.rs");
pub(super) fn solve(v:View,stage:usize,path:&[usize])->Vec<usize>{solve7(v,stage,path,None)}
pub(super) fn solve7(v:View,stage:usize,path:&[usize],economy:Option<&Budget7>)->Vec<usize>{''')
        s=once(s,'    let mut ranks=vec![i32::MIN;v.menu.len()];','''    let price=economy.map_or(price,|e|e.price);
    let mut ranks=vec![i32::MIN;v.menu.len()];''')
        s=once(s,'            estimate(b,card,&mut x,target,gap);','''            estimate(b,card,&mut x,target,gap);
            if let Some(e)=economy{e.item(card,&mut x,b);}''')
        s=once(s,'let conserve=if stage==6{12}else{0};','let conserve=if stage==6&&!economy.is_some_and(|e|e.flags&32>0){12}else{0};')
        return s.encode()
    if path=='src/bin/por.rs':
        return raw+b'''
pub(super) use combo::Budget7;
pub(super) fn rank7(v:View,path:&[usize],cost:&Budget7)->Vec<usize>{
   combo::solve7(v,6,path,Some(cost))
}
'''
    if path=='src/bin/frontier6.rs':
        code=(X/'forward7.rs').read_text(encoding='utf8')
        code=once(code,'    por::forget();\n    SEVEN_BOUND','''    por::forget();
    let mut estimate=por::Budget7::default();
    let mut ledger=vec![];
    let mut changes=0;
    SEVEN_BOUND''')
        code=once(code,'        let v=frame.view();','''        // The lean projection may omit zones. A fresh public board is required
        // for once-per-turn estimates, including the first simulated hand.
        if job.policy>=2 && (i==0 || frame.view().combat.unwrap().turn!=turn){
            if i!=0{frame=d.observe();}
            let b=frame.view().combat.unwrap();
            estimate=por::Budget7::new(b,job.policy);
            if job.detail>=2{
                ledger.push(json!([i,b.turn,estimate.countdown,estimate.escape,estimate.prob,
                    estimate.damage,estimate.capacity,estimate.budget,estimate.scarce]));
            }
        }
        let v=frame.view();''')
        code=once(code,'                _=>panic!("unknown continuation")','''                2..=63=>{
                    let new=por::rank7(v,&path,&estimate);
                    if job.detail>=2 && new.first()!=por::rank(v,6,&[]).first(){changes+=1;}
                    new
                },
                _=>panic!("unknown continuation")''')
        code=once(code,'if job.detail>=2{response["trace"]=json!(trace);}', '''if job.detail>=2{
                response["trace"]=json!(trace);response["ledger"]=json!(ledger);response["changes"]=json!(changes);
            }''')
        return once(raw.decode(),'include!("forward7.rs");',code).encode()
    return raw
def compile_revision(label):
    build7.transform=patch
    build7.build(label)
    folder=H/('clean'if label.startswith('cold')else'build')/label
    log(folder/'extra.json',dict(bridge=digest(X/'bridge7.py'),inlined=digest(X/'forward7.rs'),rule=digest(X/'economy7.rs')))
if __name__=='__main__':compile_revision(sys.argv[1])
