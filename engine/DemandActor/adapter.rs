// Demand head reads only the frozen, public R3 candidate query.
#[derive(serde::Deserialize)]
pub struct DemandHead {
    candidate: Vec<Vec<f32>>, bias: Vec<f32>, encoder: Vec<Vec<f32>>,
    offset: Vec<f32>, read: Vec<f32>,
}
thread_local! {
    static HEAD: std::cell::RefCell<Option<DemandHead>> = const { std::cell::RefCell::new(None) };
    static GATE: std::cell::RefCell<Option<Vec<f32>>> = const { std::cell::RefCell::new(None) };
}
pub fn load_demand(path: Option<&std::path::Path>) {
    HEAD.with(|cell| *cell.borrow_mut() = path.map(|p| serde_json::from_slice(&std::fs::read(p).unwrap()).unwrap()));
    set_demand(None);
}
pub fn set_demand(d: Option<[f32;2]>) {
    GATE.with(|g| *g.borrow_mut()=d.and_then(|[a,l]| HEAD.with(|h| h.borrow().as_ref().map(|head|{
        let x=[a/24.,l/8.,a.sqrt()/4.,l.signum()*l.abs().sqrt()/3.];
        head.encoder.iter().zip(&head.offset).zip(&head.read).map(|((row,b),w)|
            w*(1.+(b+row.iter().zip(x).map(|(u,v)|u*v).sum::<f32>()).tanh())).collect()
    }))));
}
fn demand_score(q:&[f32;64])->Option<f32>{
    GATE.with(|gate| gate.borrow().as_ref().map(|gate|HEAD.with(|h|{
        let h=h.borrow();let head=h.as_ref().unwrap();let x=q.map(|v|(v/3.).tanh());
        head.candidate.iter().zip(&head.bias).zip(gate).map(|((row,b),w)|
            w*(b+row.iter().zip(x).map(|(u,v)|u*v).sum::<f32>()).tanh()).sum()
    })))
}
