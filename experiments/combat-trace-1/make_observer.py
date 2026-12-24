"""Build the read-only observer from verified POR-3/a2 source, with the same locked offline recipe."""
from trbase import *
import difflib
def edit(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def collect(s):
    s=edit(s,'#[path="por.rs"] mod por;','#[path="watch.rs"] mod watch;\n#[path="por.rs"] mod por;')
    s=edit(s,'let no_net=combat && pc.skip(kind);','''let no_net=combat && pc.skip(kind);
            watch::open(live.is_none() && kind==1 && no_net && pc.zero() && steps==force_len);''')
    s=edit(s,'log["stats"]=out.stats();','''if let Some(v)=watch::take(){log["trace1"]=Value::Array(v);}
                log["stats"]=out.stats();''')
    a,s=s.split('fn open_plan(',1)
    def inject(needle,code,before=False):
        nonlocal s
        block='\n        watch::add(||json!('+code+'));\n        '
        s=edit(s,needle,block+needle if before else needle+block)
    inject('let mut redirected=false;',r'''{"type":"init","order":ranked,"hard":hard,"limit":limit,"frame":watch::frame(parent.1.view(),&parent.0)}''')
    inject('let node=queue.pop_front().unwrap();',r'''{"type":"pop","n":out.attempts+1,"prefix":node.path,"code":node.next,"ref":node.reference,"rank":node.rank,"size":queue.len(),"limit":limit,"cloned":Rc::strong_count(&node.parent)>1}''')
    inject('actions.push(next);out.transitions+=1;',r'''{"type":"step","i":out.transitions,"n":out.attempts,"path":actions,"code":next,"local":local,"frame":watch::frame(before.view(),&branch),"limit":limit,"size":queue.len()}''')
    inject('out.known_draws+=drawn;',r'''{"type":"draw","known":drawn}''')
    inject('Ok(Ok(after))=>{',r'''{"type":"after","frame":if after.view().combat.is_some(){watch::frame(after.view(),&branch)}else{Value::Null}}''')
    inject('out.budget+=order.len()-1-siblings;',r'''{"type":"order","order":order,"take":siblings,"size":queue.len(),"limit":limit}''')
    s=edit(s,'routes.a.forks+=1;queue.push_back(other_node);','routes.a.forks+=1;watch::add(||json!({"type":"push","code":other,"front":false}));queue.push_back(other_node);')
    s=edit(s,'{queue.push_front(other_node)}else{queue.push_back(other_node)}','''{
                                watch::add(||json!({"type":"push","code":other,"front":true}));
                                queue.push_front(other_node)
                            }else{
                                watch::add(||json!({"type":"push","code":other,"front":false}));
                                queue.push_back(other_node)
                            }''')
    inject('routes.observe_stop(&actions,stop);',r'''{"type":"stop","why":stop,"path":actions,"size":queue.len(),"end":end,
           "board":state.as_ref().map(spire_engine::public::boundary_board)}''')
    inject('equivalent=true;',r'''{"type":"merge","id":i}''')
    inject('routes.link(&actions,out.choices.len());',r'''{"type":"admit","id":out.choices.len(),"ambiguous":ambiguous,"path":actions}''')
    inject('out.budget+=queue.len();',r'''{"type":"finish","budget":out.budget,"pending":out.frontier_pending,"limit":limit,
            "queue":queue.iter().map(|n|json!([n.path,n.next,n.rank,n.reference])).collect::<Vec<_>>()}''')
    return a+'fn open_plan('+s
def combo(s):
    s=edit(s,'let cards=&items[..size];','''let cards=&items[..size];
    super::super::watch::add(||json!({"type":"offers","stage":stage,"path":path,"price":price,"gap":gap,
        "base":ranks,"potions":pot,"cards":cards.iter().map(|x|json!([x.menu,x.slot,x.priority,x.cost,x.reveal,x.exhaust])).collect::<Vec<_>>()}));''')
    needle='order.sort_unstable_by_key(|&i|(std::cmp::Reverse(ranks[i]),i));'
    return edit(s,needle,needle+'''
    super::super::watch::add(||json!({"type":"combo","order":order,"ranks":ranks,"value":optimum,"mask":best_mask}));''')
def staged():
    meta=read(ENGINE/'meta.json')
    assert meta['binary']['hash']==PIN
    src=ENGINE/'source'
    spec=meta['spec']
    for k,v in spec.items():
        assert fh(src/k)==v,k
    delta={};patch=[]
    for name,fn in [('collect',collect),('combo',combo),('watch',None)]:
        k=f'src/bin/{name}.rs'
        x=(src/k).read_text('utf8') if fn else ''
        y=fn(x) if fn else (H/'watch.rs').read_text('utf8')
        delta[k]=y.encode()
        patch+=difflib.unified_diff(x.splitlines(True),y.splitlines(True),'a/'+k if fn else '/dev/null','b/'+k,n=1)
    return delta,''.join(patch),meta
def run(label):
    guard(1.3e9)
    assert read(T/'baseline.json')['rows'].keys()==set(RUNS)
    path=T/'build'/label
    assert label.isalnum() and not path.exists()
    delta,patch,m=staged()
    put(path/'observer.patch',patch)
    bits={k:put(path/'source'/k,v) for k,v in delta.items()}
    for k,v in m['spec'].items():
        if k not in delta:assert put(path/'source'/k,(ENGINE/'source'/k).read_bytes())==v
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
    exe=path/'trace.exe'
    h=put(exe,(target/'release/rep22_act2_1.exe').read_bytes())
    put(path/'meta.json',dict(binary=dict(path=exe.relative_to(A).as_posix(),bytes=exe.stat().st_size,sha256=h),
        parent=PIN,modified=bits,source=sig(m['spec']),patch=fh(path/'observer.patch'),seconds=clock()-start))
    print(h,now())
