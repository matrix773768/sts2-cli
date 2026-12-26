"""Feasible HP ceiling via deliberate abstention. Reprice with the original
reader with all options enabled. Never remove the card or its draw slots."""
from suffix5 import *
D=J/'idlegrant'
def buildrest():
    def gen(n,mods):
        d=J/'build/us16';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        for header,b in [('fn legal(g:&Game,s:State,buf:&mut [u8;96])->usize{','buf'),('fn auditor_menu(g:&Game,s:State,v:&mut [u8;96])->usize{','v')]:
            assert src.count(header)==1
            name=header.split('(')[0][3:]
            src=src.replace(header,header+f"""
    let n={name}_all(g,s,{b});let mut count=0;
    for j in 0..n{{
        let act={b}[j];
        let forbid=if (1..=64).contains(&act){{g.cards[((act-1)/4)as usize].kind==PILLAGE}}
        else if (88..=90).contains(&act)||act==93{{g.cards[s.x[CHEAP]as usize-1].kind==PILLAGE}}
        else{{false}};
        if !forbid{{{b}[count]=act;count+=1}}
    }}
    count
}}
"""+header.replace(name,name+'_all'))
        return src
    mathbuild.generate=gen
    mathbuild.build('ig16',16)
def run_one(t):
    k='30178-Pillage';f=item(k)[0];g=Game(f)
    assert g.count[73]==1 and g.tags[g.x[38]-1][0]==73
    d=D/str(t);d.mkdir(exist_ok=False,parents=True)
    m=Machine('ig16',d);call=m.call
    m.call=lambda *args:call(*args,t-1)
    a=stamp(m)
    try:q=m.solve(g,g.init,t,0,11500000,670000,0,'policy.txt');b=stamp(m)
    finally:m.close()
    info=dict(key=k,root=sha(raw(f)),t=t,cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2],q=q,at=now())
    if q.get('up')=='0':
        m=Machine('nxp16',d)
        try:z=proof5.audit(m,g,g.init,t,0,1800000,'policy.txt')
        finally:m.close()
        assert z['states']==q['proof']
        info.update(high=z,certificate=hashfile(d/'policy.txt'))
    print(info.get('high'),q.get('stop'),now())
    store(d/'summary.json',info)
def report_all():
    p=read(D/'6/summary.json')
    assert p['certificate']==hashfile(D/'6/policy.txt')
    rows=list(csv.DictReader((DOC/'SUFFIX.csv').open()))
    for z in rows:
        if z['card']=='Pillage':
            assert z['upper']=='None'
            z['upper']=p['high']['value'];z['choice']='abstain'
    assert len(rows)==34
    (l,x),(u,y)=[expectation('AttackPotion',{a['card']:F(a[k])for a in rows})for k in ['lower','upper']]
    assert 'Pillage'not in y
    sheet('FULL33',rows)
    publish('FULL33-PROOF.json',dict(k=30178,lower=str(l),upper=str(u),lo=float(l),hi=float(u),choices=[x,y],at_source=p))
    print(float(l),float(u),p['high'],now())
if __name__=='__main__':
    if sys.argv[1]=='build':buildrest()
    if sys.argv[1]=='go':run_one(int(sys.argv[2]))
    if sys.argv[1]=='report':report_all()
