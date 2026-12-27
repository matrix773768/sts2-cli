"""Identify the independent failure mechanism of each masked simulation."""
from data3 import *
def check():
    import build1 as b
    guard()
    d=OUT/'limits'
    d.mkdir()
    src=(OUT/'reader/reader.rs').read_text('utf8')
    src=b.replace(src,'let mut m=f.m;','let mut m=f.m;let mut past=HashMap::default();let mut looped=false;let mut repeated=false;')
    src=b.replace(src,'if turn==96 || telegraph(g,&state).0>170{return -1}',"""
        let mark=(shift.0,shift.1,shift.2);
        if let Some(prev)=past.insert(state,mark){repeated=true;looped|=prev==mark;}
        if turn==96{return if looped{-4}else if repeated{-5}else{-1}}
        if telegraph(g,&state).0>170{return -2}
    """)
    src=b.replace(src,'if student{11}else{0},180) else{return -1};','if student{11}else{0},180) else{return -3};')
    save(d/'limits.rs',src.encode())
    b.compile_one(d,'full',['--cfg','full','--extern','combat_math_engine=../reader/libcombat_math_engine.rlib','limits.rs','-o','full.exe'])
    src=rows('full')
    out=[]
    for op in ['F2','G2','F3','G3a','G3b','G3c']:
        w,role=recipe('full',op)
        with service('limits',w) as h:
            for k in range(8):
                for r in readlog(OUT/'full'/op,k):
                    if not any(-1 in q[7:] for q in r['F']):continue
                    vals=[x for m in r['M'] for x in (m[3],m[-1])]
                    entry=src[r['index']]
                    z=send(h,'bank',entry,r['salt'],role,8,len(r['M']),*vals)
                    for a,c in zip(r['F'],z['V'],strict=True):
                        for j,(actual,cold) in enumerate(zip(a[7:],c[8:],strict=True)):
                            if actual==-1:
                                reason={-1:'step96',-2:'telegraph',-3:'proposal',-4:'deterministic_cycle96',-5:'recurrent96'}[cold]
                                out.append(dict(arm=op,source=entry['entry'][:12],phase=a[0],candidate=a[1],ticket=j,reason=reason))
                            else:assert actual==cold
        assert sum(q['arm']==op for q in out)==get(f'full/{op}/receipt.json')['counts']['cuts']
    print(Counter((v['arm'],v['reason']) for v in out))
    table('LIMITS.csv',out)
if __name__=='__main__':check()
