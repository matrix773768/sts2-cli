"""Host-only research builds bound to immutable earlier rule libraries."""
from make2 import *
def adjust(v):
    k='    let power=(i64::from(x[17])+2*i64::from(x[145])-exhausted).clamp(-3,14);'
    v=patch(v,'fn forecast(g:&Game,f:Front,style:usize)->i64{','fn forecast(g:&Game,f:Front,style:usize,study:usize)->i64{')
    v=patch(v,'forecast(self.data.p.game,f,self.cfg.leaf)','forecast(self.data.p.game,f,self.cfg.leaf,self.cfg.study)')
    v=patch(v,k,'''    // settle() expires four independent sources. Benefits already
    // reflected by paid or damage must not be credited over future turns.
    let temporary=if study&6144!=0{
        let n=[36,187,189,343].iter().map(|&i|i64::from(x[i])).sum();
        assert!(n<=i64::from(x[17]));
        n
    }else{0};
    let power=(i64::from(x[17])-temporary+2*i64::from(x[145])-exhausted).clamp(-3,14);''')
    k='    fee=fee.max(0);'
    v=patch(v,k,'''    if study&4096!=0 && !f.m.turn && temporary>0{
        // Approximate remaining swings, never a bound. Pending attack
        // effects may use one hit even with no remaining resource.
        let swings=(burst+i64::from(x[FORK]!=0)).min(3);
        fee-=temporary*swings*default_rate;
    }
'''+k)
    return v
def build(tag='w6',label='life6',option='adjust'):
    guard();root=OUT/tag;d=OUT/label
    ctor=get(root/'build.json')
    assert pin(root/'experiment.rs')==ctor['source']
    assert all(pin(root/'engine'/k)==val for k,val in ctor['lib'].items())
    v=code(root/'experiment.rs')
    for name in option.split(','):
        if name=='adjust':v=adjust(v)
        elif name=='balance':
            import balance2
            v=balance2.apply(v,local)
        else:
            mod=__import__(name)
            v=mod.apply(v,local)
    d.mkdir()
    save(d/'experiment.rs',v.encode())
    lib=root/'libcombat_math_engine.rlib'
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine='+str(lib.resolve()),'experiment.rs','-o','full.exe'])
    data=dict(binary=pin(executable_here(d)),parent=tag,option=option,src=pin(d/'experiment.rs'),lib=pin(lib),code=pin(HOME/'priceage.py'))
    print(label,save(d/'host.json',data))
def executable_here(d):return d/'full.exe'
if __name__=='__main__':build(*sys.argv[1:])
