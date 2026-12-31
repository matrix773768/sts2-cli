"""Compile from the exact bridge sources, retaining the base binary separately."""
from habitat4 import *
def change(s,x,y):
    assert s.count(x)==1,x
    return s.replace(x,y)
def base():
    mod,proj,alloc=[(BR/(n+'.rs')).read_text('utf8')for n in ('planner','project','allocation')]
    mod=change(mod,'let mut x=serde_json::to_vec(&visible(&s.f)).unwrap();if let Some(u)=&s.prior{x.extend(serde_json::to_vec(u).unwrap())}x.push(s.layer);x','''let v=s.f.view();
    // Same public equality as bridge. Avoid allocating a JSON value tree.
    let commands=v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>();
    serde_json::to_vec(&(v.combat,commands,v.masked,&s.prior,s.layer)).unwrap()''')
    mod=change(mod,'extra:usize,edges','key_ns:u64,extra:usize,edges')
    mod=change(mod,'let key=menu_code(s);','let kt=Instant::now();let key=menu_code(s);self.t.key_ns+=kt.elapsed().as_nanos() as u64;')
    mod=change(mod,'self.memo.insert(menu_code(s),b.total);','let kt=Instant::now();self.memo.insert(menu_code(s),b.total);self.t.key_ns+=kt.elapsed().as_nanos() as u64;')
    mod=change(mod,'"time":[time','"keys":z.key_ns,"time":[time')
    proj=change(proj,'else{1e8}','else{f64::INFINITY}')
    proj=change(proj,'let mut targets=tasks(b);','''if let Some(x)=countdown(b,cfg,prior){return x}
    let mut targets=tasks(b);''')
    proj=change(proj,'let v=now+values.iter()',"""// An already charged death-trigger does not vanish on apparent lethal.
            let detonation=b.enemies.iter().filter(|e|e.hp>0).map(|e|power(&e.powers,"SteamEruption")).sum::<i32>();
            if detonation>0 {
                let residual=(detonation-7).max(0)as f64;
                for x in &mut values{*x+=residual}
                for p in &mut prices{p[2]+=residual}
            }
            let v=now+values.iter()""")
    proj+='\n'+(X/'phase.rs').read_text('utf8')
    return {'planner.rs':mod,'project.rs':proj,'allocation.rs':alloc}
def compile_version(tag,bodies):
    assert not (HOST/'build'/tag).exists()
    code=(Z/'build3.py').read_text('utf8')
    start=code.index("    for f in X.glob(")
    code=code[:start]+"""    for name,body in bodies.items():
        write('src/bin/'+name,body.encode('utf8'))
        (out/name).write_bytes(body.encode('utf8'))
"""+code[code.index('    args=b.nine'):].replace("digest(X/'build3.py')","digest(X/'base4.py')")
    env=dict(globals(),bodies=bodies);exec(code[code.index('def build('):code.index("if __name__")],env);env['build'](tag)
if __name__=='__main__':compile_version('public',base())
