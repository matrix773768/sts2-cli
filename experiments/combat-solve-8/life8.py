"""Derive one-use revival memory from public HP changes, never from a relic counter."""
import observer8
from memory8 import *
def patch_revival(t):
    t=observer8.patch(t)
    def mod(a,b):
        nonlocal t
        assert t.count(a)==1
        t=t.replace(a,b)
    mod('let mut past=vec![];', 'let mut past=vec![];let mut revivals=vec![];')
    mod('                    if q["history"]==true{','''                    let mut belt=None;
                    if q["history"]==true{''')
    mod('                            past.push(json!([b.turn','''                            if has("LizardTail"){belt=Some(json!(b.potions));}
                            past.push(json!([b.turn''')
    mod('                    f=d.step(&f,k).unwrap();','''                    if belt.is_some(){tr::clear();tr::set_armed(true);}
                    f=d.step(&f,k).unwrap();
                    if let Some(pots)=belt{
                        tr::set_armed(false);assert_eq!(tr::dropped(),0);
                        let changes:Vec<_>=tr::take().iter().filter(|e|e.target_id=="rep9d_hp")
                         .map(|e|json!([e.hp_before,e.hp_after])).collect();
                        if !changes.is_empty(){revivals.push(json!([pots,changes]))}
                    }''')
    mod('shown["history"]=json!(past)','shown["history"]=json!(past);shown["revivals"]=json!(revivals)')
    return t
def build():
    preflight();meta=read(J/'build/g3/meta.json');p=J/'build/g3/source'
    target=Z/'observer/src_life'
    for k,h in meta['source'].items():
        f=p/k;assert hashfile(f)==h
        data=f.read_bytes()
        if k=='src/bin/lab.rs':data=patch_revival(data.decode()).encode()
        save(target/k,data)
    assert all(hashfile(CR/k)==h for k,h in read(Z/'parent.json')['native'].items())
    args=meta['args'][:];args[-1]=str(target/'Cargo.toml')
    assert args[8]=='4'and Path(args[0])==TOOLS/'cargo.exe'
    args[8]='1'
    execute(target,args,'observe_life',Z/'observer-target')
    binary=Z/'observer-target/release/rep22_act2_1.exe'
    save('observer/life.exe',binary.read_bytes())
    save('observer/life.json',dict(binary=hashfile(binary),code=hashfile(target/'src/bin/lab.rs'),patch=hashfile(H/'life8.py'),original=hashfile(J/'build/g3/meta.json'),args=args,at=timestamp()))
class Life(Probe):
    def __init__(self):
        exe=Z/'observer/life.exe';assert hashfile(exe)==read(Z/'observer/life.json')['binary']
        env=dict(os.environ);env.pop('OPTIMAL_4',None);env.pop('OPT5_CELL',None)
        self.p=subprocess.Popen([exe,'lab'],stdin=-1,stdout=-1,env=env)
def life_fact(ledger):
    n=0
    for pots,events in ledger:
        if any(x==0 or y==0 for x,y in events):
            if 'FairyInABottle'in pots:return None
            if not any(x==0 and y>0 for x,y in events):return None
            n+=1
    return 1-n if n<=1 else None
def census():
    rows=[r for r in preflight()if 'LizardTail'in r['rels']]
    p=Life();g=Probe('g3');data=actual(rows);result={}
    try:
        for r in rows:
            x=data[r['entry']];f,=p(**x['request'],history=True)
            ledger=f.pop('revivals');f.pop('pet');f.pop('history')
            check.history(f,x['request'])
            assert f==x['f']==g(**x['request'])[0]
            result[r['rank']]=dict(key=key(r),ledger=ledger,armed=life_fact(ledger))
    finally:p.close();g.close()
    print(len(result),Counter(x['armed']for x in result.values()))
    save('life8.gz',result)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    census()
