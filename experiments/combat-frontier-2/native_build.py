"""Isolated local build, pinned H2 source and frozen confirm1 hook."""
from native_env import *
once=build.once
def binary(tag):
    return types.FunctionType(build.binary.__code__,dict(vars(build),BASE=BASE))(tag)
def paint(tag):
    original=build.looksource('confirm1')
    assert original==(be.ten.OUT/'build/confirm1/look10.rs').read_bytes()
    if tag=='plain':return original
    s=original.decode().replace('\r\n','\n')
    s=once(s,'base:&[usize],cfg:&Value)','base:&[usize],cfg:&Value,attempts:&mut usize)')
    s=once(s,'    let chosen=(best!=0).then(||plans[best].path.clone());\n    (chosen,json!','    let mut receipt=json!')
    s=once(s,'"teststat":teststat}))','''"teststat":teststat});
    if cfg["resource"].is_object() && trials==pilot && clipped==0 {
        if let Some((ix,note))=reason(root,v,step,&plans,best,&outcomes,choices,salt,&cfg["resource"],attempts) {
            receipt["resource"]=note;
            best=ix;
        }
    }
    let path=plans[best].path.clone();
    ((path!=plans[0].path).then_some(path),receipt)''')
    return (s+'\n'+(E/'native.rs').read_text('utf8')).encode()
def overlay(s,tag):
    src=build.overlay(s)
    assert src.encode()==(be.ten.OUT/'build/confirm1/collect.rs').read_bytes()
    if tag=='plain':return src
    src=once(src,'let mut queued=std::','let mut attempts=0usize;let mut queued=std::')
    src=once(src,'&proposal,&job["por"]["look"]','&proposal,&job["por"]["look"],&mut attempts')
    return src
def make(tag):
    guard(True)
    env=dict(vars(build),BASE=BASE,SOURCE=SOURCE,overlay=lambda s:overlay(s,tag),guard=guard,
        verify=verify,looksource=paint,save=save_native,OUT=OUT)
    if tag=='plain':
        types.FunctionType(build.build.__code__,env)(tag)
    else:
        env['combo']=combo
        text=once(inspect.getsource(build.build),'        put(k,v)',"        if k=='src/bin/combo.rs':v=combo(v)\n        put(k,v)")
        exec(text,env)
        env['build'](tag)
def combo(v):
    src=v.decode().replace('\r\n','\n')
    src=once(src,'let damage_value=(damage+vuln+a.extra*a.punch.min(hits))*price;',
        'let damage_value=trade(b,damage,damage*price)+(vuln+a.extra*a.punch.min(hits))*price;')
    return (src+'\n'+(E/'native_supply.rs').read_text('utf8')).encode()
if __name__=='__main__':make(sys.argv[1])
