"""Inject the shared allocator in place of D21's choice recursion, preserve rule and scoring adapters."""
from lab3 import *
from lab import TOOL
from fractions import Fraction
from concurrent.futures import ThreadPoolExecutor
def rust(tag,src,extra=()):
    guard(True);path=W/tag;path.mkdir()
    (path/'lab.rs').write_bytes(src.encode('utf8'))
    env=dict(os.environ,FRONT_BUILD=str(A),PATH=str(TOOL)+os.pathsep+os.environ['PATH'])
    opts=['--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(TOOL.parent.rglob('*gcc.exe')))]
    cmd=[TOOL/'rustc.exe',*opts,path/'lab.rs','-o',path/'lab.exe']
    with (path/'build.log').open('xb')as fp:q=subprocess.run(cmd,cwd=path,env=env,stdout=fp,stderr=-2)
    if q.returncode: print((path/'build.log').read_text('utf8')[-1600:]);q.check_returncode()
    record(path/'pin.json',dict(src=digest(path/'lab.rs'),sha=digest(path/'lab.exe'),command=list(map(str,cmd)),include={str(k):digest(k)for k in extra}))
def prefix():
    return 'mod allocation {\n'+(X/'allocation.rs').read_text('utf8')+'\n}\n'
def setup():
    s=(P/'duo.rs').read_text('utf8')
    files=[P/'duo.rs',A/'engine.rs',A/'adapters.rs']
    for name in ['plan','fast','surface','pair_act','pair_score']:
        path=P/(name+'.rs');files.append(path)
        s=s.replace('include!("'+path.name+'");',path.read_text('utf8'))
    s=s.replace("b'D'|b'M'","b'D'|b'V'|b'X'|b'U'")
    s=s[:s.index('        self.calls+=1;',s.index('fn choose(&mut self,s:Hand'))]+'''
        unpack(&allocation::allocate(self,&PublicTurn{hand:s,depth,active:live,deal:false}))
    }
    '''+s[s.index('fn pick(&mut self,s:Hand'):]
    rust('duo',s+'\n'+prefix()+(X/'dual.rs').read_text('utf8'),files)
def flow(a,hps,arms,key):
    guard()
    path=W/'duo';exe=path/'lab.exe'
    assert digest(exe)==get(path/'pin.json')['sha']
    t=time.monotonic()
    q=subprocess.run([exe,'flow','8',str(a),','.join(hps),'24','13','0',arms],capture_output=True)
    assert not q.returncode,(q.stderr[-500:],q.stdout[-200:])
    z=list(csv.reader(q.stdout.decode().splitlines()))
    expected={(int(r['a']),r['hp']):r for r in rows(PREV/'SEAPUNK-PROOF.csv')if r['method']=='D21'}
    out=[]
    for r in z:
        if r[0]!='SCORE':continue
        hp=r[2]+'.'+r[3];v=expected[a,hp]
        assert float(r[5])==0.
        loss=float(r[4])-float(Fraction(v['opt']))
        if r[1]=='D21':assert abs(loss-float(v['R']))<1e-8
        out.append(dict(a=a,hp=hp,m=r[1],R=loss,J=float(r[4]),opt=float(Fraction(v['opt'])),count=int(r[6]),open=float(r[9]),ms=float(r[-2])/1e6))
    assert len(out)==len(hps)*len(arms.split(','))
    record(path/(key+'.gz'),dict(output=z,rows=out,s=time.monotonic()-t,clock=guard()))
    print(key,len(out),round(time.monotonic()-t,2),[round(x['R'],5) for x in out[:5]],flush=True)
def batch(mode):
    plan=get(A/'seapunk/plan.json')
    if mode=='small':flow(6,['42.48'],'D21,U21,V21,X21','small')
    if mode=='full':
        def one(a):
            f=W/'duo'/f'full-{a}.gz'
            if not f.exists():flow(a,plan['hp'],'D21,U21,V21,X21',f.stem)
            return get(f)['rows']
        with ThreadPoolExecutor(3)as pool:allrows=sum(pool.map(one,plan['new']),[])
        table('DUAL',allrows)
if __name__=='__main__':
    if sys.argv[1]=='build':setup()
    else:batch(sys.argv[1])
