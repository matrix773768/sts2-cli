//! Independent continuation tickets on fresh planning positions, never the real future.
use super::*;
use kernel9::*;
fn ticket(base:u64,sample:u64,j:u64)->f64{
    let mut z=base ^ ((sample<<20)+j).wrapping_mul(0x9e3779b97f4a7c15);
    z=(z^(z>>30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z=(z^(z>>27)).wrapping_mul(0x94d049bb133111eb);
    (((z^(z>>31))>>12)as f64+0.5)/4503599627370496.
}
fn fees(a:Action)->(u32,u32){
    match a{Action::DrinkPotion{..}=>(1,0),Action::DiscardPotion{..}=>(0,1),_=>(0,0)}
}
fn item(p:&Position,b:&Binding)->String{
    let x=board(&p.s);
    match b.run {
        Action::PlayCard{hand_idx,target}=>format!("{}({hand_idx})>{target:?}",x.hand[hand_idx].kind),
        _=>format!("{:?}",b.run)
    }
}
fn path(root:&Position,seq:&[usize])->Res<V>{
    let mut p=root.clone();let mut labels=vec![];let mut gate=None;
    for &j in seq{
        assert!(gate.is_none()&&!p.s.is_over&&j<menu(&p.s).len());
        let b=&menu(&p.s)[j];labels.push(item(&p,b));
        let y=edge(&mut Work{inspect:true,..Work::default()},&p,b,None,0.)?;
        gate=y.stop;p=y.pos
    }
    let x=board(&p.s);
    Ok(json!([labels,gate,x.energy,x.block,x.hp,x.enemies.iter().map(|e|(e.hp,e.block)).collect::<Vec<_>>(),
        x.powers,x.potions,p.spent,x.hand.iter().map(|h|&h.kind).collect::<Vec<_>>()]))
}
fn run(root:&Position,seq:&[usize],seed:u64,index:u64)->Res<V>{
    let mut w=Work{inspect:index==0,..Work::default()};
    let mut p=root.clone();let mut drink=0;let mut discard=0;let mut event=0;
    for i in 0..400{
        let ops=menu(&p.s);
        if ops.is_empty(){return Err("empty".into())}
        let j=if i<seq.len(){seq[i]}else{por9::choices(&board(&p.s),&ops,0)[0]};
        let b=&ops[j];
        let (a,d)=fees(b.run);drink+=a;discard+=d;
        let y=edge(&mut w,&p,b,Some(ticket(seed,index,event)),0.)?;
        assert!(y.stop.is_none());
        if y.law.choices>0{event+=1}
        p=y.pos;
        if p.s.is_over{
            assert!(i+1>=seq.len());
            return Ok(json!([p.spent,drink,discard,p.s.player_won,i+1,event]))
        }
    }
    Err("400-actions".into())
}
pub fn price(q:&V)->Res<V>{
    let (d,f)=replay(q)?;
    let p=project(&d,&f,q["audit_salt"].as_u64())?;
    let seqs:Vec<Vec<usize>>=serde_json::from_value(q["reprice"].clone()).unwrap();
    let mut out=vec![];
    let seed=q["tickets"].as_u64().unwrap();
    for list in seqs{
        let desc=path(&p,&list)?;
        let mut rows=vec![];
        for i in 0..q["n"].as_u64().unwrap(){rows.push(run(&p,&list,seed,i)?)}
        out.push(json!([desc,rows]))
    }
    Ok(json!({"items":out}))
}
