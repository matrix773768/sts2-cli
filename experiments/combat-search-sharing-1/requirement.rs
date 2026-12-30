// Ranking advice only. Missing prerequisites cancel promotion, never a legal edge.
// Each copy is needed once, even when sequential bindings both used ordinal zero.
fn ready_to_suggest_ss(advice:&[LabelSS],count:impl Fn(&str,i32,i32)->usize)->bool{
    if advice.len()<=1{return true}
    for (i,(kind,level,cost,_,_)) in advice.iter().enumerate(){
        if kind.is_empty(){continue}
        let need=1+advice[..i].iter().filter(|a|&a.0==kind&&a.1==*level&&a.2==*cost).count();
        if count(kind.as_str(),*level,*cost)<need{return false}
    }
    true
}
