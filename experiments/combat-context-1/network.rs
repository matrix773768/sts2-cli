struct Dense{w:Vec<Vec<f32>>,b:Vec<f32>}
impl Dense{
    fn new(a:&[V],l:usize)->Self{
        Self{w:serde_json::from_value(a[l].clone()).unwrap(),b:serde_json::from_value(a[l+1].clone()).unwrap()}
    }
    fn layer(&self,x:&[f32],relu:bool)->Vec<f32>{
        let mut out=self.b.clone();
        for (u,w)in out.iter_mut().zip(&self.w){
            assert_eq!(x.len(),w.len());
            for (a,b)in x.iter().zip(w){*u+=a*b}
            if relu{*u=(*u).max(0.)}
        }out
    }
}
struct Small{layers:[Dense;3],width:usize}
impl Small{
    fn load(t:&V)->Self{
        let a=v(&t["weights"]);
        Small{layers:[0,2,4].map(|l|Dense::new(a,l)),width:t["n"].as_u64().unwrap()as usize}
    }
    fn forward(&self,x:&[f64])->f64{
        let mut u=x.iter().map(|z|*z as f32).collect::<Vec<_>>();u[self.width..].fill(0.);
        for (i,l)in self.layers.iter().enumerate(){u=l.layer(&u,i!=2)}
        u[0]as f64*10.
    }
}
static MODELS:std::sync::OnceLock<Vec<Small>>=std::sync::OnceLock::new();
pub fn predict(x:&V,s:&[V],kind:u64)->f64{
    let n=s.len()as f64;assert!(n>0.);
    let mean=s.iter().map(|a|f(&a["deep"])-f(&a["base"])).sum::<f64>()/n;
    if kind==1{return mean}
    let fit=mean+0.5*(s.iter().map(|a|f(&a["base"])).sum::<f64>()/n-f(&x["base"]));
    if kind==2{return fit}
    let models=MODELS.get_or_init(||{
        let path=std::env::var("CX1_WEIGHTS").unwrap();
        let vals:V=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
        let name=std::env::var("CX1_NAME").unwrap();
        v(&vals["models"]).iter().filter(|m|m["name"]==name).map(Small::load).collect()
    });
    assert_eq!(models.len(),2);
    let h=encode(x,s,best(x));
    fit+models.iter().map(|m|m.forward(&h)).sum::<f64>()*0.5
}
