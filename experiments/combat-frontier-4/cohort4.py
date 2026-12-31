"""Fixed donor roster. Reverse pass on every entry. P isolated from T."""
from bench4 import *
from edition4 import TAG,F,CONFIG
from journey3 import peak
import traceback,random
cells=['1Elite','1Boss','2Elite','2Boss']
arms=['T','F','P','R','A','O','B']
configs={'F':F,'R':CONFIG['R'],'A':dict(K,cols=73),'O':K,'B':K}
def selection():
    subset=eligible()
    assert be.roster()==be.get('roles.json')
    assert subset==get(D/'INTAKE.json')['plan']['reserved']
    assert len(subset)==88 and len({(x['cell'],x['donor'])for x in subset})==88
    for k in ['i','prefix','donor']:
        assert not {x[k]for x in subset}&{r[k]for r in dev()+regression()}
    return sorted(subset,key=lambda x:hashlib.sha256(('f4/atlas/'+x['id']).encode()).hexdigest())
def orders(n):
    order=[]
    for j in range(n):
        a=arms.copy();random.Random(440212+j//14).shuffle(a)
        z=j%7;y=a[z:]+a[:z];order.append(y if j//7%2==0 else y[::-1])
    return order
def register():
    r=selection()
    plan=dict(arms=arms,configs=configs,rows=r,order=orders(len(r)),first='forward',second='reverse_per_entry',seeds=975311,
       bootstrap=19999,tag=TAG,T=fac.live_bin('confirm1'),P='W-safe@192',rule='TRANSFER.md',skip='no substitutions, complete both passes')
    lock('MIGRATION',plan,[D/'TRANSFER.md',HOST/f'build/{TAG}/pin.json',HOST/f'build/{TAG}/planner.exe',be.ten.OUT/'freeze.json',be.r1.OUT/'roles.json',BR/'pin.json',BR/'planner.exe',D/'EFFECT.json'])
def unpack():
    registered=get(D/'MIGRATION.json')
    p=registered['plan']
    assert p['rows']==selection()and p['configs']==configs and p['order']==orders(len(p['rows']))
    assert p['T']==fac.live_bin('confirm1')
    for name,h in registered['sha'].items():assert digest(R.parent/name)==h,name
    return p['rows']
def worker():
    attach()
    with fac.closing(port.api.pv.Verify()) as p:
        print('ready',flush=True)
        for raw in sys.stdin.buffer:
            r=orjson.loads(raw)
            try:
                root=port.base(r,p.probe)
                a=p.original(root)
                obj=dict(y=a,peak=sum(peak(v)for v in port.processes if v.poll()is None))
            except Exception:
                obj=dict(error=traceback.format_exc())
            sys.stdout.buffer.write(orjson.dumps(obj)+b'\n');sys.stdout.flush()
class PWorker:
    def __init__(self):
        self.p=subprocess.Popen([sys.executable,'-B','-u',__file__,'service'],stdin=-1,stdout=-1)
        assert self.p.stdout.readline().strip()==b'ready'
    def original(self,r):
        self.p.stdin.write(orjson.dumps(r)+b'\n');self.p.stdin.flush()
        data=orjson.loads(self.p.stdout.readline())
        assert 'error'not in data,data
        self.peak=data['peak']
        return data['y']
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def run(group,start,stop,rep):
    attach();guard(True)
    data=dev()if group.startswith('dry')else unpack()
    rootdir=W/group;order=orders(len(data))
    assert rep in [0,1]
    t0=time.monotonic();clk=port.clock()
    todo=[(j,a)for j in range(start,min(stop,len(data)))for a in order[j][::1-2*rep] if not (rootdir/f'{rep}-{j}-{a}.gz').exists()]
    if not todo:return
    tag=f'{rep}-{todo[0][0]}-{todo[0][1]}-{time.time_ns()}'
    with ExitStack()as stack:
        use=lambda h:stack.enter_context(fac.closing(h))
        h=use(port.Host('confirm1',math=False));v=use(PWorker());b=use(Client(TAG,rootdir/(tag+'.log')));prior=use(oldrun.Planner('bridge',rootdir/(tag+'-bridge.log')))
        record(rootdir/(tag+'.json'),dict(wall=time.monotonic()-t0,cpu=port.clock()-clk,resources=guard(),utc=now()))
        for j,m in todo:
            r=data[j];guard()
            result=dict(r=r,m=m,j=j,rep=rep,when=now(),batch=tag)
            try:
                t=time.perf_counter_ns()
                public=port.base(r,h.probe)
                req=port.req(r)
                result.update(build=time.perf_counter_ns()-t,enc=public['frame']['enc'],entry=public['frame']['board']['hp'])
                c=port.clock()
                if m in configs:
                    y=measure(prior if m=='B'else b,dict(**req,options=configs[m],save=True))
                    result.update(cpu=port.clock()-c,whole=y['request'])
                    assert y['entry']==result['entry']
                else:
                    if m=='P':y=v.original(r)
                    else:
                        y=port.run(h,public,r,{},True)['result']
                        assert y['backend']=='native'
                    assert y['proof']
                    result.update(cpu=y['cpu'],whole=y['whole'])
                result.update(result=y)
                assert 'error'not in y and y['settled']>=0 and (y['settled']>0)==y['won']
                if rep:
                    q=get(rootdir/f'0-{j}-{m}.gz')
                    if 'error'not in q:
                        assert all(q['result'][k]==y[k] for k in ('settled','won','tape'))
                assert len(set(port.processes))==len(port.processes)
                result.update(peak_workers=sum(peak(p)for p in port.processes if p.poll()is None)+getattr(v,'peak',0))
            except Exception as ex:
                result.update(error=str(ex),stack=traceback.format_exc())
                print('ERROR',j,m,result['stack'][-650:],flush=True)
                if group.startswith('dry'):raise
            record(rootdir/f'{rep}-{j}-{m}.gz',result)
            if m==order[j][::-1 if rep else 1][-1]:
                print(group,rep,j,round(time.monotonic()-t0),guard()['free'],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='service':worker()
    elif sys.argv[1]=='lock':register()
    else:run(sys.argv[1],*map(int,sys.argv[2:]))
