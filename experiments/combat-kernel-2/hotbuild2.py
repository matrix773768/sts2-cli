from vproject2 import narrow,edit,HERE
def hot(src,profile):
    narrow(src,profile)
    p=src/'src'
    f=p/'environment.rs';x=f.read_text('utf8')
    for field in ('opening: bool,','history: Vec<String>,','revision: u64,'):
        assert x.count('\n    '+field)==1,field
        x=x.replace('\n    '+field,'\n    pub(crate) '+field)
    f.write_text(x,'utf8')
    f=p/'entity_input/frame.rs';f.write_text(f.read_text('utf8')+'\n'+(HERE/'active.rs').read_text('utf8'),'utf8')
    f=f.with_name('mod.rs');f.write_text(f.read_text('utf8')+'\npub use frame::Active;\n','utf8')
    f=p/'bin/collect.rs';x=f.read_text('utf8')
    start=x.index('fn open_plan(');end=x.index('#[path="future.rs"]',start)
    z=x[start:end]
    # Generate the specialized loop from the frozen FIFO code. Mode 28 has no live agenda, redirects or dynamic caps.
    z=z.replace('fn open_plan(','fn active_plan(')
    z=edit(z,'let mut out=OpenMenu::default();','''assert!(nq.mode==28 && por::cfg().anchor==0 && nq.kernel&32!=0);
    let mut out=OpenMenu::default();let mut hv=[0u64;16];let mut hist=[0u64;17];
    let mut fallback_examples=Vec::new();''')
    z=edit(z,'let parent=Rc::new((shell,frame));','''let anchor=shell;
    let mut branch=anchor.clone();
    let parent=Rc::new((anchor.active(),frame));hv[0]=1;hv[1]=1;''')
    z=z.replace('Frontier{','ActiveNode{').replace('BranchFrame::','ActiveFrame::')
    z=edit(z,'let mut redirected=false;','')
    z=edit(z,'&parent.0,parent.1.view()','&anchor,parent.1.view()')
    a=z.index('        if !redirected');b=z.index('        por::cost(1,clone_clock)',a)
    z=z[:a]+'''        let clone_clock=Instant::now();let node=queue.pop_front().unwrap();
        hv[2]+=1;
        if !branch.clean_combat() {branch=anchor.clone();hv[3]+=1;}
        let mut frame=match Rc::try_unwrap(node.parent) {
            Ok((active,f))=>{branch.install(active);hv[4]+=1;ActiveFrame::Owned(f)},
            Err(shared)=>{branch.install(shared.0.clone());hv[5]+=1;ActiveFrame::Shared(shared)}
        };
        let mut replayed=false;let mut chain=0usize;
'''+z[b:]
    z=edit(z,'let before=frame.frame();let Some(local)','''let action=frame.frame().view().menu[next];
            let reason=if k&128!=0 && actions.len()>=2{1}
               else if k&256!=0 && frame.frame().view().combat.unwrap().choice.is_some(){2}
               else if frame.frame().view().combat.unwrap().hand.len()>10{3}
               else if !matches!(action,PlayCard{..}|DrinkPotion{..}|EndTurn|CombatResolveChoice{..}){4}
               else{0};
            if !replayed && reason!=0{
                let t=Instant::now();
                let (newbranch,obs)=kernel::prefix(&anchor,&actions);
                if nq.micro!=0 {
                    assert!(newbranch.audit_compatible(&branch),"fallback {:?}",actions);
                    if fallback_examples.len()<6{fallback_examples.push(json!([&actions,next,reason]));}
                }
                branch=newbranch;frame=ActiveFrame::Owned(obs);
                replayed=true;hv[6]+=1;hv[7]+=actions.len()as u64;
                hv[9+reason]+=1;hv[14]+=por::ns(t);
            }
            if nq.micro!=0{
                let (r,_) = kernel::prefix(&anchor,&actions);
                assert!(r.audit_compatible(&branch),"bad restoration {:?} -> {}",actions,next);
            }
            if !replayed {chain+=1;hv[8]+=1;}else{hv[9]+=1;}
            let before=frame.frame();let Some(local)''')
    z=edit(z,'if use_v{branch.vstep','if !replayed{branch.vstep')
    z=edit(z,'let parent=Rc::new((branch.clone(),after));','let parent=Rc::new((branch.active(),after));hv[1]+=1;hv[15]+=live as u64;')
    a=z.index('else if queue_mode{agenda.push');b=z.index('else{queue.push_back(other_node)}',a)
    z=z[:a]+z[b:]
    z=edit(z,'agenda.finish(&mut queue)','assert_eq!(agenda.len(),0)')
    z=edit(z,'routes.observe_stop(&actions,stop);','hist[chain.min(16)]+=1;routes.observe_stop(&actions,stop);')
    z=edit(z,'if nq.micro!=0 {extra["micro"]','''extra["hv"]=json!({"counts":hv,"segments":hist,"fallback":fallback_examples,"bytes":std::mem::size_of::<spire_engine::entity_input::Active>()});
    if nq.micro!=0 {extra["micro"]''')
    a=x[x.index('struct Frontier {'):x.index('fn all_ranked(')]
    b=x[x.index('enum BranchFrame {'):x.index('fn audit_binding(')]
    defs=(a+b).replace('Frontier','ActiveNode').replace('BranchFrame','ActiveFrame').replace('(Driver,','(spire_engine::entity_input::Active,')
    x=x[:end]+defs+'\n'+z+x[end:]
    x=edit(x,'let out=open_plan(&d,a,f,r,net,&ranked,salt,size.0,nq,&mut extra);','''let out=if nq.kernel&64!=0 {active_plan(&d,a,f,r,net,&ranked,salt,size.0,nq,&mut extra)}
                  else{open_plan(&d,a,f,r,net,&ranked,salt,size.0,nq,&mut extra)};''')
    f.write_text(x,'utf8')
    f=f.with_name('kernel.rs');x=f.read_text('utf8')
    x+='''
pub(super) fn prefix(root:&Driver,moves:&[usize])->(Driver,Frame){
    assert!(PLAN_C.with(|c|c.borrow().is_none()));
    let mut d=root.clone();let mut frame=d.observe();
    for &i in moves{
        let next=(0..frame.view().menu.len()).find(|&k|frame.native_index(k)==Some(i)).unwrap();
        let (event,_,c)=advance(&mut d,&frame,next);
        assert!(c.is_none());
        frame=event.unwrap().unwrap();
    }
    assert!(!sts2_core::REP12_SPECULATIVE.with(|c|c.get())&&!sts2_core::REP12_OPEN.with(|c|c.get()));
    assert_eq!(sts2_core::REP12_KNOWN.with(|c|c.get()),0);
    (d,frame)
}
'''
    f.write_text(x,'utf8')
