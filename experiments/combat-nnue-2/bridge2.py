"""One persistent inference service, isolated from historical host modules."""
from env2 import *
from contextlib import contextmanager
from time import perf_counter_ns as now
sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
from clocks8 import stamp,duration
D='state count ix word length paid draw turn base blen bpaid bdraw bturn auto n q0p qjp gen trunc edges filter score calls neural trials decisions total hits reused cache plans kept alltrunc walks cuts'.split()
A='ix word length paid draw turn fork choice intent successor won screen total'.split()
L='id phase m accepted tickets probes cuts chosen word length paid draw turn salt'.split()
def executable(build):
    return OUT/build/'full.exe'
def model(name):
    return OLD if name=='old' else OUT/name/'PC.bin'
@contextmanager
def service(build,weights='old',output=None):
    guard()
    with subprocess.Popen([executable(build),model(weights),*([output] if output else [])],
                          stdin=-1,stdout=-1,bufsize=1,text=True) as p:
        try:yield p
        finally:
            p.stdin.close()
            assert p.wait()==0
def send(p,cmd,row,*v):
    line=' '.join(map(str,[cmd,*row['code'],*row['state'],*v]))
    p.stdin.write(line+'\n')
    p.stdin.flush()
    out=defaultdict(list)
    while True:
        line=p.stdout.readline()
        if not line:raise RuntimeError((cmd,row.get('rank'),p.poll()))
        key,*a=line.split()
        q=list(map(int,a))
        if key=='Z':
            out['ns']=q[0]
            return dict(out)
        out[key].append(q)
def unpack(line):
    if len(line)==len(D)-1:line=[*line,0]
    return dict(zip(D,line,strict=True))
def path(q):
    return list(q['word'].to_bytes(q['length'],'little'))
def battle(p,r,arm,w,n,salt,check=False):
    start=stamp()
    a=send(p,'verify' if check else 'battle',r,arm,w,n,salt)
    clock=duration(start,stamp())
    (paid,won,last),=a['B']
    assert sum(unpack(d)['paid'] for d in a['D'])==paid
    return dict(paid=paid,won=won,last=last,steps=a['D'],ns=a['ns'],wall=clock['wall'],cpu=clock['cpu'],salt=salt)
def trace(p,r,b):
    v=send(p,'trace',r,b['salt'],*(x for d in b['steps'] for x in d[3:5]))
    assert [d[5] for d in b['steps']]==[c[0] for c in v['C']] and v['B']==[[b['won'],b['last']]]
    return v['S']
def test(build):
    row=get('dev.gz')['groups']['S'][0]
    with service(build) as p:
        for mode in ['mu','once','G','T','E2','G4','T4','T1']:
            b=battle(p,row,mode,12,6,29513,True)
            t=trace(p,row,b)
            assert t[0]==row['state']
            assert b['won']
            print(mode,b['paid'],len(t),round(b['wall']/1e6,2),[z[1] for z in b['steps']])
        a=send(p,'price',row,*t[0],12,6,284,999)
        assert all(min(z[5:])>=z[3] for z in a['Q'])
    # Reject an incorrectly tagged head before even reading an input frame.
    bad=subprocess.run([executable(build),HOME/'env2.py'],input=b'',capture_output=True)
    assert bad.returncode and b'panicked' in bad.stderr
    print('negative: rejected unknown header')
if __name__=='__main__':test(sys.argv[1])
