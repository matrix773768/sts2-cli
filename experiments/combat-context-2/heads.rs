// Return the value residual and the corrected relative actions separately.
pub fn forecast(x:&V, s:&[V], mask:bool)->(f64,f64,usize,Vec<f64>){
    let models=MODELS.get_or_init(||{
        let path=std::env::var("CTX2_WEIGHTS").unwrap();
        let vals:V=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
        v(&vals["models"]).iter().filter(|m|m["name"]=="V4").map(Small::load).collect()
    });
    assert_eq!(models.len(),2);
    assert!(!s.is_empty()&&x.get("deep").is_none()&&x.get("bills").is_none());
    let mut head=0.;let mut bills=Vec::new();
    for j in 0..list(x).len(){
        let mut h=encode(x,s,j);
        if mask{h[51..].fill(0.)}
        let [a,b]=[models[0].forward(&h),models[1].forward(&h)];
        if j==best(x){head=(a[0]+b[0])*0.5;}
        let d=if j==best(x){0.}else{(a[1]+b[1])*0.5};
        bills.push(gap(x,j)+d)
    }
    let ix=(0..bills.len()).min_by(|&a,&b|bills[a].partial_cmp(&bills[b]).unwrap()).unwrap();
    (head,(-bills[ix]).max(0.),ix,bills)
}
