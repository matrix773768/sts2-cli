// Cascade has two distinct phases. During collection the pending prefix
// is unavailable for shuffles or draws. Only afterwards are targets sampled.
// Scope: one Cascade, at most two targets, at most one extra fixed draw
// (Shrug It Off), no nested choices or on-damage triggers.
const CASCADE:u8=99;
const ORDER_N:usize=152;
fn cascade_play(g:&Game,s:State,queue:&[usize],source:usize,physical:bool)->(u64,Mass){
    if s.won(){return (1,vec![(s,1)])}
    if queue.is_empty(){
        let mut z=s;add(&mut z.r,source);
        return (1,vec![(z,1)])
    }
    let k=queue[0];let c=g.cards[k];
    assert!(matches!(c.kind,0..=5|7|11|12|13|23|24|39|41|47));
    if ethereal(c){
        let mut z=s;add(&mut z.r,k);
        return cascade_play(g,z,&queue[1..],source,physical)
    }
    let mut targets=if c.target==1{(0..2u8).filter(|&j|s.x[j as usize]!=0).collect::<Vec<_>>()}else{vec![0]};
    if physical{targets.reverse()}
    assert!(!targets.is_empty());
    let mut chunks=vec![];
    for j in targets{
        let mut temp=s;
        assert_eq!(temp.x[CHEAP],0);temp.x[CHEAP]=k as u8+1;
        add(&mut temp.h,k);
        let action=play(g,temp,88+j);
        assert_eq!(action.cost,0);
        assert_eq!(action.state.x[CHOICE],0);
        let (den,branches)=branches(g,action,physical);
        let mut parts=vec![];
        for (state,w) in branches{
            let (d,v)=cascade_play(g,state,&queue[1..],source,physical);
            parts.push((w,d,v))
        }
        let (d,v)=conditional(parts);
        assert_eq!(d%den,0);
        chunks.push((1,d,v))
    }
    conditional(chunks)
}
fn collect_chain(g:&Game,mut s:State,q:&mut Vec<usize>,k:usize,physical:bool)->(u64,Mass){
    if q.len()==s.x[ORDER_N]as usize||s.b==0&&s.r==0{
        s.x[ORDER_N]=0;
        return cascade_play(g,s,q,k,physical)
    }
    if s.b==0{s.b=s.r;s.r=0}
    let mut parts=vec![];
    assert_eq!(s.x[TOP],0);
    for (j,w) in items(s.b,physical){
        let mut y=s;take(&mut y.b,j);q.push(j);
        let (d,v)=collect_chain(g,y,q,k,physical);
        q.pop();
        parts.push((w,d,v))
    }
    conditional(parts)
}
