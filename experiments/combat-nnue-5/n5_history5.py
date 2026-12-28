"""Historical finite-case diagnostic only. Do not route these to the unbounded E58 service."""
from treeops5 import *
import wire5
V52=Z/'v52'
def build_diag(tag):
    guard();check_v2()
    d=OUT/'math'/tag;d.mkdir(parents=True)
    src=(V52/'experiment.rs').read_text('utf8')
    assert digest(V52/'experiment.rs')==get(Z/'closed.json')['private']['v52/experiment.rs'][1]
    for f,h in get(V52/'build.json')['lib'].items():
        f=Path(f).name
        v=(V52/'engine'/f).read_bytes()
        assert sha(v)==h
        if f=='lib.rs':
            append=(OUT/'math/net3/engine/lib.rs').read_bytes().removeprefix((V/'engine/lib.rs').read_bytes())
            assert append.strip().startswith(b'pub fn show5(')
            v+=append
        save(d/'engine'/f,v)
    lib=d/'libcombat_math_engine.rlib'
    compile5(d,'lib',['--crate-name','combat_math_engine','--cfg','feature="meter"','--crate-type','rlib','engine/lib.rs','-o',lib.name])
    for module in ['definitions5','facts5','online5']:
        save(d/(module+'.rs'),(HOME/(module+'.rs')).read_bytes())
    src=once(src,'use combat_math_engine::*;','mod facts5;mod definitions5;mod online5;use combat_math_engine::*;')
    base=(HOME/'tree5.rs').read_text('utf8').split('fn price5(')[0]
    facts=(HOME/'mathfacts.rs').read_text('utf8').split('fn dump5(')[0]
    src=once(src,'pub(super) fn execute(){',wire5.names()+facts+base+'pub(super) fn execute(){boot5();')
    src=once(src,'let mut y=forecast(self.data.p.game,f,self.cfg.leaf);','''let mut y=if let Some(m)=LIB5.get().unwrap().first(){
            assert!(f.m.state.x[121]>0 && self.cfg.study&1024==0);
            let (u,d)=m.predict(&math_facts(self.data.p.game,f.m),true,false);
            (1000.*(u as f64+128.*d as f64)).round()as i64
        }else{forecast(self.data.p.game,f,self.cfg.leaf)};''')
    src=once(src,'q.emit(at.elapsed().as_nanos(),cmd!="grove");','''q.emit(at.elapsed().as_nanos(),cmd!="grove");
        for (j,a) in q.nodes[0].acts.iter().enumerate(){
            let s=a.f.m.state.x;
            let z=math_facts(g,a.f.m);
            let (u,d)=if !a.f.m.state.won() && LIB5.get().unwrap().len()>0{
                LIB5.get().unwrap()[0].predict(&z,true,false)
            }else{(0.,0.)};
            println!("O {j} {} {} {} {} {} {} {} {} {} {} {}",s[295],s[302],s[303],s[296],s[0],s[120],s[380],z.flags,z.holes,pico(u as f64),pico(d as f64))
        }''')
    save(d/'serve.rs',src.encode())
    cmd=compile5(d,'serve',['--cfg','full','--extern','combat_math_engine='+str(lib),'serve.rs','-o','serve.exe'])
    save(d/'meta.json',dict(sha=digest(d/'serve.exe'),cmd=cmd,src=digest(d/'serve.rs'),lib=digest(lib)))
def run(tag):
    if not (OUT/'math'/tag/'meta.json').exists():build_diag(tag)
    rows=[]
    for name in ['Open','a51','a173','b51','b173']:
        with tree(tag,[] if name=='Open' else [name])as p:
            for k,dst,idx in [('48_7','duel-open/48_7-Open.gz',4),('59_7','south/59_7-Press.gz',0)]:
                old=get(Z/dst);g=old['initial'];s=old['steps'][idx]['s']
                cfg=old['cfg']
                assert list(cfg.values())==[10,128803,6,9,36000,0,60000]
                v=request5(p,g,'vine',[*cfg.values(),1,0,0,*s])
                ref=get(Z/'duel-point/Open.gz')['F'] if idx else old['calls'][0]['offers']
                if name=='Open':
                    assert v['F']==ref
                    if idx:assert [z[2]for z in v['T'][:2]]==[77,0]
                save(f'history/{tag}/{k}-{name}.gz',v)
                for j,f in enumerate(v['F']):
                    assert f[2:8]==ref[j][2:8]
                    mark,b3,b2,b1,dmg,foe,me,mm,flags,gaps,u,death=v['O'][j]
                    path=list(f[2].to_bytes(f[3],'little'))
                    chosen=j==v['N'][0][2]
                    row=dict(key=k,model=name,j=j,path=' '.join(map(str,path)),chosen=int(chosen),c=f[4],bomb=b3*3+b2*2+b1,payload=dmg,
                        foe=foe,hp=me,fork=mm,flags=flags,gaps=gaps,paid=u/1e12 if name!='Open'else'',risk=death/1e12 if name!='Open'else'',
                        direct=f[8]/1e9,final=f[-1]/1e9,extra=v['T'][j][2],D2=v['M'][j][3]/1e12,D3=v['M'][j][4]/1e12)
                    if chosen or idx and j<2:print(k,name,j,path,chosen,row['direct'],row['final'],row['extra'])
                    rows.append(row)
    table('HISTORY.csv',rows)
if __name__=='__main__':run(sys.argv[1])
