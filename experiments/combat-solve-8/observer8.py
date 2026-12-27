"""Project one visible companion and the player's own past actions; no changes to rules."""
from build8 import *
def patch(text):
    def mod(a,b):
        nonlocal text
        assert text.count(a)==1,a
        text=text.replace(a,b)
    mod('    json!({"board":b,','''    let pet=r.combat.as_ref().and_then(|s|
        s.creatures.iter().find(|c| c.species==Some(sts2_core::MonsterKind::Wuppy))
        .map(|c| c.current_hp));
    json!({"pet":pet,"board":b,''')
    mod('let q:Value=serde_json::from_str(&line.unwrap()).unwrap();','''let q:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let mut past=vec![];''')
    mod('f=d.step(&f,k).unwrap();','''if q["history"]==true{
                        let v=f.view();
                        if let Some(b)=v.combat{
                            let played=match v.menu[k]{
                                RunAction::PlayCard{hand_idx,..}=>json!([b.hand[hand_idx].kind,b.hand[hand_idx].card_type]),
                                RunAction::EndTurn=>json!(["end","end"]),
                                _=>json!(null),
                            };
                            let has=|a:&str|b.relics.iter().any(|r|r.0==a);
                            past.push(json!([b.turn,has("Pendulum"),has("JossPaper"),has("TuningFork"),b.exhaust.len(),played]));
                        }else if !past.is_empty() && !past.last().unwrap().is_null(){ past.push(json!(null)) }
                    }
                    f=d.step(&f,k).unwrap();''')
    mod('if q["init"]==true{log.push(view(d,f))}','''if q["init"]==true{
            let mut shown=view(d,f);
            if q["history"]==true{shown["history"]=json!(past)}
            log.push(shown)
        }''')
    return text
def prepare():
    preflight()
    meta=read(J/'build/g3/meta.json')
    p=J/'build/g3/source'
    assert hashfile(J/'build/g3/lab.exe')==meta['binary']['sha256']
    target=Z/'observer/src8'
    for k,h in meta['source'].items():
        f=p/k;assert hashfile(f)==h
        data=f.read_bytes()
        if k=='src/bin/lab.rs':data=patch(data.decode()).encode()
        save(target/k,data)
    assert all(hashfile(CR/k)==h for k,h in read(Z/'parent.json')['native'].items())
    args=meta['args'][:];args[-1]=str(target/'Cargo.toml')
    assert args[8]=='4'and Path(args[0])==TOOLS/'cargo.exe'
    args[8]='1'
    execute(target,args,'observer',Z/'observer-target')
    binary=Z/'observer-target/release/rep22_act2_1.exe'
    save('observer/visible.exe',binary.read_bytes())
    save('observer/visible.json',dict(binary=hashfile(binary),code=hashfile(target/'src/bin/lab.rs'),
        patch=hashfile(H/'observer8.py'),original=hashfile(J/'build/g3/meta.json'),args=args,at=timestamp()))
class Visible(Probe):
    def __init__(self):
        exe=Z/'observer/visible.exe';assert hashfile(exe)==read(Z/'observer/visible.json')['binary']
        env=dict(os.environ);env.pop('OPTIMAL_4',None);env.pop('OPT5_CELL',None)
        self.p=subprocess.Popen([exe,'lab'],stdin=-1,stdout=-1,env=env)
if __name__=='__main__':prepare()
