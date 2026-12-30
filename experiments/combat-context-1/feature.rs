// Only public menus and purchased evidence enter this module. The standalone
// worker and live tree compile this file verbatim. No file or simulator API.
use serde_json::Value as V;
pub fn f(v:&V)->f64{v.as_f64().unwrap()}
fn bit(b:bool)->f64{if b{1.}else{0.}}
fn bound(x:f64)->f64{x.clamp(-4.,4.)}
fn avg(a:&[f64])->f64{a.iter().sum::<f64>()/(a.len().max(1) as f64)}
fn v(a:&V)->&[V]{a.as_array().unwrap()}
fn list(a:&V)->&[V]{v(&a["menu"])}
fn best(a:&V)->usize{a["first"].as_u64().unwrap()as usize}
fn tag(a:&V)->&str{a[1].as_str().unwrap()}
fn card(a:&V)->&str{tag(a).split('/').next().unwrap()}
fn gap(a:&V,j:usize)->f64{f(&list(a)[j][2])-f(&a["base"])}
fn overlap(a:&V,b:&V)->f64{
    let x=v(&a["pub"]["h"]);let y=v(&b["pub"]["h"]);
    let mut n=0;
    for (i,c)in x.iter().enumerate(){
        if x[..i].iter().filter(|d|*d==c).count()<y.iter().filter(|d|*d==c).count(){n+=1}
    }
    n as f64/(x.len().max(y.len()).max(1)as f64)
}
fn like(m:&V,n:&V)->f64{
    let real= !matches!(card(m),"choice"|"end"|"potion"|"");
    let a=if real&&tag(m)==tag(n){1.}else if real&&card(m)==card(n){0.7}
          else if tag(m)==tag(n){0.32}else{0.};
    a+0.12*bit(m[4]==n[4])+0.08*bit(m[5]==n[5])+0.08*bit(v(&m[0]).len()==v(&n[0]).len())
}
pub const BASE:usize=33;
pub const MU:usize=BASE+5;
pub const PAIR:usize=MU+13;
pub const ACT:usize=PAIR+11;
pub const SIZE:usize=ACT+6;
pub fn encode(a:&V,src:&[V],j:usize)->Vec<f64>{
    let x=v(&a["pub"]["x"]);let b=f(&a["base"]);
    let scale=[80.,3.,15.,20.,100.,3.,22.,18.,2.,2.,3.,5.,4.,6.,10.,3.,10.];
    let m=&list(a)[j];let first=&list(a)[best(a)];
    let mut z=x.iter().zip(scale).map(|(u,s)|bound(f(u)/s)).collect::<Vec<_>>();
    let dmg=(f(&x[3])-f(&x[2])).max(0.);
    let alt=list(a).iter().enumerate().filter(|(l,_)|*l!=best(a)).map(|(l,_)|gap(a,l)).fold(50.,f64::min);
    z.extend([b/50.,(b-f(&x[0]))/40.,dmg/15.,(f(&x[4])-f(&x[6]))/50.,
        list(a).len()as f64/5.,alt/10.,f(&a["via"])/12.,gap(a,j)/12.,bit(j==best(a)),
        v(&m[0]).len()as f64/4.,bit(m[3]==true),bit(m[4]==true),bit(m[5]==true),f(&m[6])/10.,
        bit(card(m)=="choice"),bit(card(m)==card(first))]);
    assert_eq!(z.len(),BASE);
    if src.is_empty(){z.resize(SIZE,0.);return z.into_iter().map(bound).collect()}
    let bs=src.iter().map(|s|f(&s["base"])).collect::<Vec<_>>();
    let ds=src.iter().map(|s|f(&s["deep"])-f(&s["base"])).collect::<Vec<_>>();
    let by=avg(&bs);let dy=avg(&ds);let n=src.len()as f64;
    let fit=dy+0.5*(by-b);
    z.extend([n.ln_1p()/2.,by/50.,dy/20.,(b-by)/10.,fit/14.]);
    let mut stat=[0.;13];let mut ac=[0.;11];let mut ad=[0.;6];
    let mut sum_w=0.;let mut self_w=0.;
    for (i,s) in src.iter().enumerate(){
        let y=v(&s["pub"]["x"]);let u=overlap(a,s);
        let mut diff=0.;
        for (k,d)in [(1,2.),(2,10.),(3,10.),(4,40.),(6,14.),(7,10.),(8,1.5),(9,1.5),(10,2.)]{
            diff+=((f(&x[k])-f(&y[k]))/d).abs();
        }
        let q=like(m,&list(s)[best(s)]);
        let w=((u-1.)*4.-diff*0.5+q).exp();
        let dev=ds[i]-dy;
        let err=dev+0.5*(bs[i]-by);
        for (k,val)in [u,q,diff/6.,(bs[i]-by)/12.,(f(&y[6])-f(&x[6]))/18.,
            (f(&y[7])-f(&x[7]))/14.,(f(&y[8])-f(&x[8]))/2.].iter().enumerate(){
            stat[k]+=val*err/n/5.;
        }
        stat[7]+=dev.abs()/n/10.;stat[8]+=err.abs()/n/10.;
        stat[9]+=w*dev;stat[10]+=w*err;stat[11]+=w*bs[i];
        stat[12]+=w*w;sum_w+=w;
        let bills=v(&s["bills"]);let old=best(s);
        let new=s["chosen"].as_u64().unwrap()as usize;
        let save=f(&bills[old])-f(&s["deep"]);
        let mut by_action=[0.;9];let mut den=0.;
        for (l,t)in list(s).iter().enumerate(){
            let sim=like(m,t);let weight=(sim*3.-(gap(s,l)-gap(a,j)).abs()/16.).exp();
            let after=f(&bills[l])-f(&s["deep"]);
            let corr=f(&bills[l])-f(&t[2]);
            let rel=after-save-gap(s,l);
            for (k,val)in [corr-dy,after,gap(s,l),bit(l==old),bit(l==new),rel,after-gap(s,l),
                bit(rel< -2.),bit(rel>2.)].iter().enumerate(){by_action[k]+=weight*val}
            den+=weight;
        }
        for val in &mut by_action{*val/=den}
        let wt=w.sqrt();self_w+=wt;
        for (k,val)in [save/10.,bit(old!=new),like(m,&list(s)[new]),like(first,&list(s)[new]),by_action[0]/10.,
             by_action[1]/10.,by_action[2]/10.,by_action[3],by_action[4],
             (f(&bills[old])-bs[i]-dy)/12.,bit(list(s).len()==1)].iter().enumerate(){ac[k]+=wt*val}
        for (k,val)in [by_action[5]/10.,by_action[6]/10.,by_action[7],by_action[8],
             (gap(s,new)+save)/10.,(like(m,&list(s)[new])-like(m,&list(s)[old]))*save/10.].iter().enumerate(){ad[k]+=wt*val}
    }
    stat[9]/=sum_w*10.;stat[10]/=sum_w*10.;stat[11]=(stat[11]/sum_w-by)/10.;
    stat[12]/=sum_w*sum_w;
    z.extend(stat);z.extend(ac.map(|u|u/self_w));z.extend(ad.map(|u|u/self_w));
    assert_eq!(z.len(),SIZE);
    z.into_iter().map(bound).collect()
}
