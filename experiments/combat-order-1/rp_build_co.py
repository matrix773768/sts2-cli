"""Isolated native overlay. All non-target calls and P-A stay on the unmodified reference."""
from co import *
from rp_compile import compile_rs,inventory
def patch(p,a,b):
    s=p.read_text(encoding='utf8')
    assert s.count(a)==1,(p,a)
    p.write_text(s.replace(a,b),encoding='utf8')
def build():
    safe()
    origin=CD/'build'/read(CD/'build/ready-rep22_act2_1.json')['dir']
    target=Z/'build'/('native'+str(time.time_ns()));shutil.copytree(origin,target)
    c=target/'src/bin/collect.rs';m=target/'src/capacity/model.rs'
    patch(m,'let mut logits = vec![];', 'if co_active(){CO_ROWS.with(|s|s.borrow_mut().clear());} let mut logits = vec![];')
    patch(m,'logits.push(if outside', 'if co_active() && !outside{co_hidden(&self.logit,a,self.readout.run(&future)[0],adjustment);} logits.push(if outside')
    patch(c,'let actor_timer=Instant::now();','''let co_target=job["co"]==true && sampled.is_none() && combat && v.run.act==2
                 && encounter.is_some_and(|e|matches!(e.1,"Elite"|"Boss")) && queued.is_empty() && steps>=force_len;
            let co_greedy=co_target && job["co_budget"]==0;
            let co_trace=job["co_capture"].get(steps.to_string()).unwrap_or(&Value::Null);
            if co_target{co_set(co_trace);}
            co_net::co_begin(co_target,&job["co_head"]);
            let actor_timer=Instant::now();''')
    patch(c,'let ranked=ranked_actions(&p,&pred.logits);','''let ranked=co_rank(v,&p,&pred.logits,&[],!co_greedy);
            if co_greedy{native=ranked[0];}''')
    patch(c,'let out=open_plan(&d,a,f,r,net,&ranked,salt,job["transition_limit"].as_u64().unwrap_or(32) as usize);',
      '''let cap=if co_target{job["co_budget"].as_u64().unwrap()}else{job["transition_limit"].as_u64().unwrap_or(32)};
                let out=open_plan(&d,a,f,r,net,&ranked,salt,cap as usize);''')
    patch(c,'let ordinary=encounter.is_some_and(|e|matches!(e.1,"Normal"|"Weak"|"Ordinary"));',
    '''if co_target {
                log["co"]=json!({"calls":CO_ACCOUNT.with(|v|v.get()),"limit":job["co_budget"],"root":ranked,
                    "actor":job["co_tag"],"greedy":co_greedy,"masked":v.masked});
                if !co_trace.is_null(){
                    log["co"]["menus"]=Value::Array(CO_PATHS.with(|v|std::mem::take(&mut *v.borrow_mut())));
                    log["co"]["weights"]=json!(co_net::co_weights());
                }
                if co_greedy{log["actor"]=json!(native);log["baseline_binding"]=json!(audit_binding(v,native));}
                co_net::co_stop();
            }
            let ordinary=encounter.is_some_and(|e|matches!(e.1,"Normal"|"Weak"|"Ordinary"));''')
    patch(c,'fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy)->Vec<usize>{',
       'fn open_scores(v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy,path:&[usize],reference:bool)->Vec<usize>{')
    patch(c,'all_ranked(v,&ranked_actions(&p,&logits))','all_ranked(v,&co_rank(v,&p,&logits,path,reference))')
    patch(c,'open_scores(after.view(),a,f,r,net);','open_scores(after.view(),a,f,r,net,&actions,reference);')
    patch(c,'c_menu:&\'a [Value], fast1_cards:', 'co_pending:bool, c_menu:&\'a [Value], fast1_cards:')
    patch(c,'let query=Query{c_menu:&choices,','let query=Query{co_pending:b.choice.is_some(),c_menu:&choices,')
    for path,overlay in ((c,'rank.rs'),(m,'head.rs')):
        with path.open('a',encoding='utf8') as f:f.write('\n'+(D1/overlay).read_text('utf8')+'\n')
    before=inventory(origin)
    refs=compile_rs(target,['rep22_act2_1'],Z/'build/target')
    assert inventory(origin)==before
    print(put(Z/'build.json',dict(binary=refs['rep22_act2_1'],source=target.name,parent=before,code=inventory(target),active=pin(CD/'build/active.json'))))
if __name__=='__main__':build()
