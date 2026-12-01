type Vector = [f32; 32];
use std::cell::Cell;
thread_local! {static TIMING:Cell<Option<[u64;7]>>=const {Cell::new(None)};}
pub fn timing_start(enable:bool){TIMING.set(if enable {Some([0;7])}else{None});}
pub fn timing_read()->Option<[u64;7]>{TIMING.get()}
fn stamp()->Option<Instant>{if TIMING.get().is_some(){Some(Instant::now())}else{None}}
fn measured(i:usize,t:Option<Instant>){if let (Some(t),Some(mut c))=(t,TIMING.get()){
    c[i]+=t.elapsed().as_nanos() as u64;TIMING.set(Some(c));
}}
type Matrix = [[[f32;8];8];4];
struct Local {
    entity: Vec<Row>,
    valid: Vec<bool>,
    kv: Vec<Row>,
    matrix: Matrix,
    scale: f32,
}
struct Memory {
    sigmoid: bool,
    rounds: usize,
    seed: Linear<32,64>,
    source: Linear<64,64>,
    target: Linear<64,64>,
    kv: Linear<64,64>,
    query: Linear<64,32>,
    update: Linear<32,64>,
    output: Linear<64,64>,
    write: Option<Linear<64,68>>,
}
fn logistic(x:f32)->f32 {1./(1.+(-x).exp())}
fn apply_memory(m:&Matrix,q:&Vector)->Vector {
    std::array::from_fn(|i| {
        let start=i/8*8;
        (0..8).map(|j| m[i/8][i%8][j]*q[start+j]).sum()
    })
}
impl Memory {
    fn load(w:&Weights)->Option<Self>{
        let arm=w.doc["arm"].as_str().unwrap_or("R0");
        if arm=="R0"{return None}
        assert!(matches!(arm,"R1"|"R2"|"R3"));
        let rounds=w.doc["reads"].as_u64().unwrap_or(2) as usize;
        assert!((1..=2).contains(&rounds));
        Some(Self{sigmoid:arm=="R1",rounds,
            seed:Linear::load(w,"memory.seed",true),source:Linear::load(w,"memory.source",false),
            target:Linear::load(w,"memory.target",false),kv:Linear::load(w,"memory.kv",true),
            query:Linear::load(w,"memory.query",true),update:Linear::load(w,"memory.update",true),
            output:Linear::load(w,"memory.output",false),
            write:if arm=="R3" && w.doc["write"]!=false{Some(Linear::load(w,"memory.write",true))}else{None}})
    }
    fn prepare(&self,entity:Vec<Row>,valid:Vec<bool>)->Local {
        let start=stamp();
        let kv:Vec<Row>=entity.iter().zip(&valid).filter(|(_,v)|**v)
            .map(|(e,_)|self.kv.run(e).map(f32::tanh)).collect();
        let scale=1./(kv.len().max(1) as f32).sqrt();
        let mut matrix=[[[0.;8];8];4];
        if !self.sigmoid {
            for z in &kv {for h in 0..4 {for i in 0..8 {for j in 0..8 {
                matrix[h][i][j]+=z[32+8*h+i]*z[8*h+j];
            }}}}
            for head in &mut matrix {for row in head {for x in row {*x*=scale;}}}
        }
        measured(1,start);Local{entity,valid,kv,matrix,scale}
    }
    fn action(&self,c:&Local,a:&Vector,src:i32,tgt:i32)->Row {
        let start=stamp();let mut q=self.seed.run(a);
        for (i,layer) in [(src,&self.source),(tgt,&self.target)] {
            if let Ok(i)=usize::try_from(i){if c.valid[i]{add(&mut q,&layer.run(&c.entity[i]),1.);}}
        }
        q=q.map(f32::tanh);
        measured(2,start);let mut write=None;
        for t in 0..self.rounds {
            let start=stamp();let query=self.query.run(&q).map(f32::tanh);
            let mut read=if self.sigmoid {
                let mut accum=[0.;32];
                for z in &c.kv {for h in 0..4 {
                    let o=8*h;
                    let gate=logistic((0..8).map(|j|query[o+j]*z[o+j]).sum::<f32>()/8f32.sqrt());
                    for j in 0..8 {accum[o+j]+=gate*z[32+o+j];}
                }}
                accum.map(|x|x*c.scale)
            } else {apply_memory(&c.matrix,&query)};
            if let Some((key,delta))=&write as &Option<(Vector,Vector)> {
                for h in 0..4 {
                    let o=h*8;
                    let dot=(0..8).map(|j|key[o+j]*query[o+j]).sum::<f32>();
                    for j in 0..8 {read[o+j]+=delta[o+j]*dot;}
                }
            }
            measured(3,start);let start=stamp();let u=self.update.run(&read);
            for j in 0..64 {q[j]=(q[j]+0.5*u[j].tanh()).tanh();}
            measured(4,start);if t+1<self.rounds {if let Some(layer)=&self.write {
                let start=stamp();
                let z=layer.run(&q);
                let mut key:Vector=std::array::from_fn(|j|z[j]);
                for row in key.chunks_exact_mut(8){
                    let norm=row.iter().map(|v|v*v).sum::<f32>().sqrt().max(1e-6);
                    for v in row{*v/=norm;}
                }
                let prev=apply_memory(&c.matrix,&key);
                write=Some((key,std::array::from_fn(|i|logistic(z[64+i/8])*(z[32+i].tanh()-prev[i]))));
                measured(5,start);
            }}
        }
        let start=stamp();let output=self.output.run(&q);measured(6,start);output
    }
}
