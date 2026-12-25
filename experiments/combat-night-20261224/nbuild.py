"""Isolated build. Only the planner, root cut and diagnostics are added to DEEP-1/d1."""
from nbase import *
import difflib
SRC=DEEP/'build/d1'
LINK='75858abd53c00a97c5a0a62f689e4ad790a2fec2e2086e8aca2343b25cab2752'
def edit(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def collect(s):
    def sub(a,b):
        nonlocal s
        s=edit(s,a,b)
    sub('#[path="por.rs"] mod por;','#[path="front.rs"] mod front;\n#[path="por.rs"] mod por;')
    sub('let replay_clock = std::time::Instant::now();','''let replay_clock = std::time::Instant::now();
        let mut reused=0usize;
        let share=job["por"]["nshare"]==true && live.is_none() && sampled.is_none() && audit_at.is_none()
                   && job["por_entry"]==true && fork.is_none() && task=="A" && !train;
        let start_restore=if share{front::ticks()}else{(0,0)};''')
    sub('for (pos,physical) in prefix.iter().enumerate() {','''if share{
                assert!(!assisted && job["pct"].as_i64().unwrap_or(0)==0 && !outer_battle && !prefix.is_empty());
                if let Some((original,n))=front::ancestor(seed,prefix){
                    d=original;frame=d.observe();reused=n;
                }
            }
            for (pos,physical) in prefix.iter().enumerate().skip(reused) {''')
    sub('profile.prefix_ns=replay_clock.elapsed().as_nanos() as u64;', '''if share && reused!=job["prefix"].as_array().unwrap().len(){
            front::deposit(seed,job["prefix"].as_array().unwrap(),&d);
        }
        let restore=if share {let t=front::ticks();json!([reused,replay_clock.elapsed().as_nanos()as u64,
            t.0-start_restore.0,t.1-start_restore.1])}else{Value::Null};
        profile.prefix_ns=replay_clock.elapsed().as_nanos() as u64;''')
    sub('let mut root_seen=Value::Null;','''let mut root_seen=Value::Null;
        let mut nframes:Vec<Value>=vec![];
        let ndebug=top && job["por"]["nframes"]==true;
        let ncut=top && job["por"]["ncut"]==true;
        let nq=if top { front::Options::get(&job["por"]) }else{ Default::default() };
    ''')
    sub('let no_net=combat && pc.skip(kind);','''let no_net=combat && pc.skip(kind);
            if ndebug && combat {
                nframes.push(front::frame(v,&d,steps));
            }
            let nclock=if top && nq.counters && combat && kind==1{front::ticks()}else{(0,0)};''')
    sub('let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0);','''let mut extra=Value::Null;
                let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0,nq,&mut extra);
                if !extra.is_null(){log["nplan"]=extra;}
                if nq.counters {
                    let (cpu,cycles)=front::ticks();
                    log["proposer"]=json!([cpu.wrapping_sub(nclock.0),cycles.wrapping_sub(nclock.1)]);
                }''')
    # End AFTER H/F, proposal pricing and commit but BEFORE any real hidden draw/attack.
    sub('if let Some(next)=queued.pop_front(){native=next;}', '''if ncut && !menu_log.is_empty() {
            let x=menu_log.last_mut().unwrap();
            x["submission"]=json!({"lead":queued.front().copied().unwrap_or(native),"committed":queued,"public":front::frame(v,&d,steps)});
            if nq.comparison!=0 { x["witness"]=json!(front::tags(nq.comparison)); }
            break "NightRoot".into();
        }
        if let Some(next)=queued.pop_front(){native=next;}''')
    sub('let episode=report.last_mut().unwrap();','''let episode=report.last_mut().unwrap();
        if share{episode["nrestore"]=restore;}\n        if ndebug{episode["night"]=Value::Array(nframes);}''')
    sub('prior:&[usize],salt:u64,limit:usize)->OpenMenu{','prior:&[usize],salt:u64,limit:usize,nq:front::Options,extra:&mut Value)->OpenMenu{')
    sub('let mut redirected=false;','''let mut redirected=false;
    let mut program=front::Program::new(nq,&parent.0,parent.1.view(),&ranked,limit);''')
    sub('let node=queue.pop_front().unwrap();','''let node=queue.pop_front().unwrap();''')
    sub('actions.push(next);out.transitions+=1;', '''actions.push(next);out.transitions+=1;
            if nq.tie || nq.measure {program.mark(&actions,before.view(),next);}
            if nq.detail {program.record(&actions,before.view(),next,&branch,out.transitions);}''')
    sub('let order=if por::cfg().mode>0','let mut order=if por::cfg().mode>0')
    sub('let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()));','''let fav=if nq.mode!=0 {program.route(after.view(),&branch,&actions,reference,&mut order)}else{None};
                    let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()));''')
    sub('if routes.scheduled(&actions,other){queue.push_front(other_node)}else{queue.push_back(other_node)}','''if routes.scheduled(&actions,other)||fav==Some(other){queue.push_front(other_node)}else{queue.push_back(other_node)}''')
    sub('routes.observe_stop(&actions,stop);','''if nq.mode!=0 || nq.detail { program.stop(&actions,stop,out.transitions); }
        routes.observe_stop(&actions,stop);''')
    sub('routes.label(&actions,out.choices.len(),state.is_some());','''if nq.tie||nq.measure{program.accept(&actions,state.is_none(),out.transitions);}
            routes.label(&actions,out.choices.len(),state.is_some());''')
    sub('let mut execution=chosen;', '''let mut execution=chosen;
                if nq.tie && (reference || forced) {
                    execution=front::conserve(&choices,&log,chosen);
                    if execution!=chosen {log["ntie"]=json!([chosen,execution]);}
                }''')
    sub('routes.done();out.frontier_pending', '''if nq.mode!=0 || nq.detail || nq.tie || nq.measure { *extra=program.finish(&out.choices); }
    routes.done();out.frontier_pending''')
    sub('    out\n}\n\n\n#[path="future.rs"]','    if nq.comparison!=0{front::compare(nq.comparison,exact);}\n    out\n}\n\n\n#[path="future.rs"]')
    sub('let mut program=front::Program::new(nq,','''let mut registry=front::Registry::default();
    let mut agenda=front::Agenda::default();
    let queue_mode=matches!(nq.mode,5|6|8|9|10|11|13..=18);
    let mut program=front::Program::new(nq,''')
    sub('while out.transitions<limit && !queue.is_empty(){','while out.transitions<limit && (!queue.is_empty()||agenda.len()>0){')
    sub('let node=queue.pop_front().unwrap();','let node=queue.pop_front().unwrap_or_else(||agenda.pop());')
    sub('limit.saturating_sub(queue.len())','limit.saturating_sub(queue.len()+agenda.len())')
    sub('for &other in order.iter().skip(1).take(siblings) {','for (sibling,&other) in order.iter().skip(1).take(siblings).enumerate() {')
    sub('||fav==Some(other){queue.push_front(other_node)}else{queue.push_back(other_node)}',
        '||fav==Some(other){queue.push_front(other_node)}else if queue_mode{agenda.push(other_node,nq.mode,sibling+1,&origin,nq.detail)}else{queue.push_back(other_node)}')
    sub('let mut equivalent=false;let mut ambiguous=false;', '''let (equivalent,ambiguous)=if nq.mode>=5 {
                registry.classify(&value,&state,&out.choices,&exact)
            }else{
                let mut equivalent=false;let mut ambiguous=false;''')
    sub('if equivalent{out.duplicates+=1;continue}', '''    (equivalent,ambiguous)
            };
            if equivalent{out.duplicates+=1;continue}''')
    sub('routes.done();out.frontier_pending','''if nq.mode>=5{
        extra["lookup"]=json!(registry.meter());extra["agenda"]=agenda.stats();
        if nq.mode>=13{extra["mlp"]=agenda.feedback();}
        agenda.finish(&mut queue)
    }
    routes.done();out.frontier_pending''')
    sub('path:Vec<usize>, next:usize, reference:bool, rank:usize','path:Vec<usize>, next:usize, reference:bool, rank:usize, local:[i32;2]')
    sub('path:vec![],next,reference:rank==0,rank}','path:vec![],next,reference:rank==0,rank,local:[0,0]}')
    sub('next:other,reference:false,rank:node.rank}', 'next:other,reference:false,rank:node.rank,local:[1+sibling as i32,node.local[1]+1]}')
    sub('let mut registry=front::Registry::default();','''let mut labels:Vec<Value>=vec![];
    let origin=if nq.mode>=12 {front::Origin::start(parent.1.view())}else{Default::default()};
    let mut registry=front::Registry::default();''')
    sub('let (mut branch,mut frame)=match Rc::try_unwrap(node.parent)', '''if nq.mode==12{origin.note(&node,out.transitions,&mut labels);}
        let (mut branch,mut frame)=match Rc::try_unwrap(node.parent)''')
    sub('extra["lookup"]=json!(registry.meter());','''if nq.mode==12{extra["labels"]=Value::Array(labels);}
        extra["lookup"]=json!(registry.meter());''')
    # 19: lossless FIFO. All back-of-queue items beyond the optimistic one
    # transition per remaining pop ceiling are accounted for without materializing
    # Drivers or path vectors. No credit is reclaimed, even at barriers.
    # 20-23: give FIFO a protected head, then service by learned rank.
    sub('11|13..=18);','11|13..=18|20..=27);')
    sub('    let queue_mode=matches!', '''    let mut ghosts=0usize;let mut cghost=0usize;let mut avoided=0usize;
    let skip_tail=nq.mode==19 && por::cfg().anchor==0;
    let queue_limit=if matches!(nq.mode,22|23|27){2816.max(limit)}else{limit};
    let queue_mode=matches!''')
    sub('unwrap_or_else(||agenda.pop());','unwrap_or_else(||agenda.pop(nq.mode>=20 && out.transitions<nq.work));')
    sub('let siblings=(order.len()-1).min(limit.saturating_sub(queue.len()+agenda.len()));', '''let siblings=(order.len()-1).min(queue_limit.saturating_sub(queue.len()+ghosts+agenda.len()));''')
    sub('frame=if siblings==0 {BranchFrame::Owned(after)}', '''let live=if skip_tail{
                        let reachable=limit.saturating_sub(out.transitions+queue.len()+1);
                        let live=reachable.min(siblings);
                        if live<siblings {
                            // There is still a preferred continuation which must consume a
                            // transition before any of these siblings can be popped.
                            assert!(fav.is_none());
                            assert!(!order.iter().skip(1+live).take(siblings-live).any(|i| routes.scheduled(&actions,*i)));
                            ghosts+=siblings-live;
                            if after.view().combat.is_some_and(|b|b.choice.is_some()){cghost+=siblings-live;}
                            if live==0 {avoided+=1}
                        }
                        live
                    }else{siblings};
                    frame=if live==0 {BranchFrame::Owned(after)}''')
    sub('take(siblings).enumerate()', 'take(live).enumerate()')
    sub('    routes.done();out.frontier_pending+=queue.iter()', '''    if skip_tail{
        assert_eq!(out.invalid,0);
        if ghosts>0{assert_eq!(out.transitions,limit);}
        out.budget+=ghosts;out.frontier_pending+=cghost;
        extra["tail"]=json!([ghosts,cghost,avoided]);
    }
    routes.done();out.frontier_pending+=queue.iter()''')
    sub('let binding=audit_binding(before.view(),next);','let original=next;let binding=||audit_binding(before.view(),original);let bound=(nq.mode<19).then(binding);')
    assert s.count('"event":stop,"binding":binding}')==2
    s=s.replace('"event":stop,"binding":binding}', '"event":stop,"binding":bound.unwrap_or_else(binding)}')
    return s
def fitted():
    d=T/'student/models/M0'
    q=read(d/'curve.json')
    assert q['head']==fh(d/'student.rs') and q['args']==fh(d/'args.json')
    assert read(d/'args.json')['source']==fh(H/'sibling.rs')
    p=T/'student/models/M1'
    a=read(p/'curve.json')
    assert a['args']==fh(p/'args.json')and a['head']==fh(p/'student.rs')
    assert read(p/'args.json')['public']==fh(H/'sibling.rs')
    return (d/'student.rs').read_text('utf8')+'\nmod pair_model {\n'+(p/'student.rs').read_text('utf8')+'}\n'
def staged():
    meta=read(SRC/'meta.json')
    assert meta['binary']['hash']==LINK
    src=SRC/'source'
    spec=meta['spec']
    for k,v in spec.items():
        assert fh(src/k)==v,k
    delta={};patch=[]
    for name,fn in [('collect',collect),('por',lambda s:edit(s,'open_plan(d,a,f,r,net,&prior,salt,cap);','open_plan(d,a,f,r,net,&prior,salt,cap,Default::default(),&mut Value::Null);')),('front',None)]:
        k=f'src/bin/{name}.rs'
        x=(src/k).read_text('utf8') if fn else ''
        y=fn(x) if fn else ((H/'front.rs').read_text('utf8')+'\n'+(H/'joint.rs').read_text('utf8')+'\n'+(H/'agenda.rs').read_text('utf8')+'\n'+(H/'sibling.rs').read_text('utf8')+'\n'+(H/'priority.rs').read_text('utf8')+'\n'+fitted())
        delta[k]=y.encode()
        patch+=difflib.unified_diff(x.splitlines(True),y.splitlines(True),'a/'+k if fn else '/dev/null','b/'+k,n=1)
    return delta,''.join(patch),meta
def run(label):
    guard(1.3e9)
    checktime(1950)
    path=T/'build'/label
    assert label.isalnum() and not path.exists()
    delta,patch,m=staged()
    put(path/'overlay.patch',patch)
    bits={k:put(path/'source'/k,v) for k,v in delta.items()}
    for k,v in m['spec'].items():
        if k not in delta:assert put(path/'source'/k,(SRC/'source'/k).read_bytes())==v
    args=m['args'][:];args[-1]=str(path/'source/Cargo.toml')
    tool=Path(args[0]).parent
    target=T/'build/target'
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(target),
        CARGO_HOME=str(W/'infra3a-tools/build-cargo'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    start=clock()
    with (path/'build.log').open('xb') as f:
        r=subprocess.run(args,cwd=path,env=env,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        print((path/'build.log').read_text('utf8',errors='replace')[-2200:]);r.check_returncode()
    exe=path/'night.exe'
    h=put(exe,(target/'release/rep22_act2_1.exe').read_bytes())
    put(path/'meta.json',dict(binary=dict(path=exe.relative_to(A).as_posix(),bytes=exe.stat().st_size,sha256=h),
        parent=LINK,modified=bits,source=sig(m['spec']),patch=fh(path/'overlay.patch'),seconds=clock()-start))
    print(label,h,now(),clock()-start)
