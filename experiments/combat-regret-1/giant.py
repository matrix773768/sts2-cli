"""Capacity-only derivative. The evidence search and alternate probability checks stay byte-identical."""
from study import *
from build5 import compile5,once
def build():
    z=lock();src=OUT/'build/b';d=OUT/'build/c';assert not d.exists()
    for n in ('definitions5.rs','facts5.rs','online5.rs'):save(d/n,(src/n).read_bytes())
    s=(src/'serve.rs').read_text('utf8')
    s=once(s,'unique<=2000000','unique<=7100000')
    s=once(s,'let mut d=Lab{map:HashMap::default(),log:vec![UNKNOWN]',
        'let mut d=Lab{map:HashMap::with_capacity_and_hasher(unique,Default::default()),log:vec![UNKNOWN]')
    save(d/'serve.rs',s.encode())
    args=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    print(save(d/'meta.json',dict(source=digest(d/'serve.rs'),sha=digest(d/'serve.exe'),cmd=args,parent=digest(src/'serve.rs'))))
def large(i):
    i=int(i);lock();assert i in (0,6)
    r=rows('dev')[i];x,q=read('dev',i)
    with serve('c')as p:
        a=solve(p,r,q[0],GIANT,1,2400,7100000)
        old=get(f'heavy/b-g-{i}.gz')
        for k in range(6):
            n=q[0]['n']
            assert old['RS'][k][:22]==a['RS'][k][:22] and old['RC'][k*n:(k+1)*n]==a['RC'][k*n:(k+1)*n]
        save(f'heavy/c-g-{i}.gz',a)
        t=point(q[0],a);print(i,a['RS'][-1],t['L']/Q,hp(t['U']),t['reg']/Q,hp(t['cap']))
def summary():
    output=[]
    for file in sorted((OUT/'heavy').glob('*.gz')):
        i=int(file.stem.split('-')[-1]);q=read('dev',i)[1][0];z=get(file)
        for k,s in enumerate(z['RS']):
            t=point(q,z,k)
            output.append(dict(test=file.stem,i=i,enc=rows('dev')[i]['enc'],limit=s[1],actual=s[16],nodes=s[6],unique=s[14],rows=s[9],
                 entry_L=hp(t['L']),entry_U=hp(t['U']),commit_L=hp(t['B']),commit_U=hp(t['H']),regret=hp(t['reg']),ceiling=hp(t['cap']),
                 finite=t['finite'],closed=t['closed'],verify=s[17]+s[18],ms=t['elapsed']))
    table('HEAVY.csv',output)
if __name__=='__main__':
    from measure import hp
    for name in sys.argv[1:]:
        if name.isdigit():large(name)
        else:globals()[name]()
