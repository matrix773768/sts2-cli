// Retain frozen RC parents. Repeat the same edge with a fresh copy or live-state restore.
// First pass times child-only and copy/advance/drop, second also saves a queue parent on normal return.
fn blocks(edges:&[Edge])->Value{
    use spire_engine::entity_input::GAUGE;
    let mut series=vec![];
    let mut workspace=edges[0].d.clone();
    for rd in 0..3{
        for arm in 0..3{
            let mode=(arm+rd)%3;
            let mut sums=[[[0u64;18];6];10];
            set(true);
            for j in 0..edges.len(){
                let e=&edges[if rd==1{edges.len()-1-j}else{j}];
                let v=e.f.view();let b=v.combat.unwrap();let a=v.menu[e.f.native_index(e.i).unwrap()];
                let ty=if b.choice.is_some(){5}else{match a{
                    EndTurn=>6,
                    PlayCard{hand_idx,..}=>{
                        let card=&b.hand[hand_idx];
                        if e.kind==3{3}else if e.draw{4}else if card.kind=="StrikeIronclad"{0}
                        else if card.kind=="DefendIronclad"{1}else if card.card_type=="Power"{2}
                        else if card.card_type=="Attack"{7}else{8}
                    },
                    _=>9,
                }};
                let line=&mut sums[ty][e.kind];line[0]+=1;
                let live=e.d.active();
                for enqueue in [false,true]{
                    if !workspace.clean_combat(){workspace=e.d.clone();line[16]+=1}
                    GAUGE.with(|x|x.set([0;6]));
                    let alloc=crate::allocs();let start=Instant::now();
                    let mut buf=None;
                    let d=if mode==2{workspace.install(live.clone());&mut workspace}else{buf=Some(e.d.clone());buf.as_mut().unwrap()};
                    let setup=por::ns(start);
                    let t=Instant::now();let (event,n,state)=motion(d,&e.f,e.i,mode>0);
                    let duration=por::ns(t);
                    assert_eq!(kind(&event).0,e.kind);assert_eq!(n>0,e.draw);
                    if enqueue && event.is_ok(){
                        if let Ok(Ok(frame))=event{
                            if mode==2{let mut q=std::collections::VecDeque::with_capacity(1);
                                q.push_back((std::rc::Rc::new((d.active(),frame)),e.path.clone()));drop(std::hint::black_box(q));}
                            else{let mut q=std::collections::VecDeque::with_capacity(1);
                                q.push_back((std::rc::Rc::new((d.clone(),frame)),e.path.clone()));drop(std::hint::black_box(q));}
                        }
                    }else{drop(event);}
                    drop(state);
                    // buf's conditional initialization is scoped to this iteration. Charge destruction here.
                    drop(buf);
                    let elapsed=por::ns(start);let end=crate::allocs();
                    if enqueue{line[5]+=elapsed;line[14]+=end[0]-alloc[0];line[15]+=end[1]-alloc[1];}
                    else{
                        let trace=GAUGE.with(|x|x.get());line[1]+=trace[0];line[2]+=duration;line[3]+=setup;line[4]+=elapsed;
                        line[6]+=end[0]-alloc[0];line[7]+=end[1]-alloc[1];
                        for i in 1..6{line[7+i]+=trace[i]}
                        line[13]+=n as u64;
                    }
                }
            }
            series.push(json!([rd,mode,sums]));
        }
    }
    set(false);
    json!({"checks":edges.len(),"matrix":series})
}
