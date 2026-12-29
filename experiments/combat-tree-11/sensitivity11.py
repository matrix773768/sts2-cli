"""Read-only diagnostic fork of the locked feature encoder for DEV action endpoints."""
from depth11 import *
def build_probe():
    import make2
    d=OUT/'features'
    entry='        "collect"|"label"=>'
    text=(bundle()/'tree.rs').read_text()
    key=next(x for x in text.splitlines()if x.strip().startswith(entry.strip()))
    code=make2.patch(text,key,(HOME/'inspect_head.rs').read_text()+'\n'+key)
    save('features/probe.rs',code.encode())
    write_new=lambda p,v:save(p.relative_to(OUT),v)
    compile_here=types.FunctionType(make2.b.compile_one.__code__,dict(vars(make2.b),write=write_new))
    compile_here(d,'probe',['--cfg','full','--extern','combat_math_engine='+str(bundle()/'libcombat_math_engine.rlib'),
                   'probe.rs','-o','probe.exe'])
    save('features/built.json',dict(probe=digest(d/'probe.exe'),code=digest(d/'probe.rs'),base=digest(bundle()/'tree.rs')))
def measure_inputs():
    locked()
    fields='phase hp0 life life_test steam steam_test hit hit_test quote life_quote steam_quote changed_life changed_steam turn_end'.split()
    if not (OUT/'features/built.json').exists():build_probe()
    p=OUT/'features/probe.exe'
    assert digest(p)==get('features/built.json')['probe']
    rows=[]
    with closing(Tree())as lab,subprocess.Popen([p,ft.G1],stdin=-1,stdout=-1,text=True,bufsize=1)as handle:
        for j,pair in dev():
            x=get(f'dev/expanded/1Boss-{j}.gz')['math']
            req,_=oldmath.sample('dev',*pair)
            f,=lab.p(**req,init=True,history=True)
            bars,g=opening(f,lab.u)
            assert not bars
            s=g.init
            last=set()
            n=0
            for q in x['quotes']:
                n+=len(q['path'])
                last.add(n-1)
            for i,(idx,act)in enumerate(zip(x['tape'],x['codes'],strict=True)):
                assert w.compare8(g,s,lab.u,f)[act]==idx
                if i in last:
                    r=ft.send(handle,'sensitivity',dict(code=g.code,state=g.init),*s,act)
                    if 'A'in r:
                        z=dict(zip(fields,r['A'][0],strict=True))
                        rows.append(dict(j=j,enemy=g.enemy,step=i+1,**z))
                    else:assert r['K']==[[1]]
                nf,=lab.p(actions=[idx])
                if 'board' not in nf:break
                s,paid,num,den=lab.advance(g,s,act,lab.u,f['board']['hp'],nf,[0]*3)
                assert paid==x['paid'][i] and [num,den]==x['law'][i]
                f=nf
        handle.stdin.close()
        assert handle.wait()==0
    write(DOC/'DEV_INPUTS.csv',csvbytes(rows))
    for key,subset in [('life',[r for r in rows if r['life']!=r['life_test']]),
                       ('steam',[r for r in rows if r['steam']!=r['steam_test']and r['phase']<7]),
                       ('blast',[r for r in rows if r['steam']!=r['steam_test']and r['phase']==7])]:
        tag='life' if key=='life'else 'steam'
        info(key,len(subset),sum(r['changed_'+tag]for r in subset),sum(r['quote']!=r[tag+'_quote'] for r in subset))
if __name__=='__main__':measure_inputs()
