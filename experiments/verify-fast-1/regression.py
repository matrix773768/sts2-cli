"""Cheap gates on public engineering fixtures. Never calls the policy or creates labels."""
from common import *
import host,records as rec,gate,spec,copy,orjson
checks=rec.checks
class Inject:
    def __init__(self):self.rows=[]
    def record(self,name,scope,ok):
        assert ok,name
        self.rows.append(dict(test=name,scope=scope,passed=True))
    def reject(self,name,scope,f):
        try:f()
        except (AssertionError,KeyError,ValueError,RuntimeError,IndexError,EOFError,OSError):
            return self.record(name,scope,True)
        raise RuntimeError(('false acceptance',name))
def binary(role,rows):
    v=subprocess.run([base.resolve(read(T/'build'/host.VERSION/'meta.json')['binary'],A),role],
       input=b''.join(orjson.dumps(g)+b'\n' for g in rows),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
       timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
    if v.returncode:raise RuntimeError(v.stderr.decode('utf8',errors='replace')[-200:])
    return [tuple(orjson.loads(x) for x in line.split(b'\t',1)) for line in v.stdout.splitlines()]
def reference(test):
    # Exact-key repeats, interleaved conditions and reversed prefixes against answers of immutable old proof.
    jobs=[(x,y) for role,js,ys in read(T/'pilotF4/b0/FROZEN/main/1270453320/1-wire.gz') if role=='paired' and 'paired_sample' in js[0]
          for x,y in zip(js,ys,strict=True)]
    jobs.sort(key=lambda pair:len(pair[0]['prefix']))
    j,z=jobs[0];k,b=jobs[-1]
    assert k['prefix']!=j['prefix']
    group=[j,j,k,j,k]
    pairs=binary('paired',[[j],group])
    (init,out),(hot,out2)=pairs
    test.record('exact-hit-no-create','native',init['create']==1 and hot['create']==0 and hot['hit']==5 and out==[z] and out2==[z,z,b,z,b])
    test.record('reverse-and-repeat','native',binary('paired',[group[::-1]])[0][1]==out2[::-1])
    test.record('cold-restart','native',binary('paired',[[j]])[0][1]==out)
    test.reject('cache-regression-sentinel','instrumentation',lambda:hit(dict(hot,create=1)))
    hit(hot)
    test.reject('prefix-binding','native',lambda:binary('paired',[[j,dict(j,prefix=j['prefix']+[999999])]]))
    test.reject('seed-mismatch','native',lambda:binary('paired',[[j,dict(j,seed=j['seed']^4294967295)]]))
    test.record('bad-real-action','native',binary('paired',[[dict(j,paired_audit=[999999])]])[0][1][0]['status']=='illegal')
    return dict(cold=init,warm=hot,job=sig(j),answer=sig(out))
def hit(meta):
    assert meta['hit']==5 and meta['create']==0 and meta['prefix']>=0
def regression(folder,fp):
    assert fp=="pilotF4"
    test=Inject()
    sentinel=reference(test)
    p=T/'probe/fixed4';a=read(p/'TRAIN.gz');tr=read(p/'tr.gz')
    origin=host.poentry.encounter(host.donor(host.order('fixed',True,1)[0]),2)
    checks.online(a,a['seed'],origin)
    checks.actual(a,tr)
    def change(name,f):
        y=orjson.loads(orjson.dumps(a));f(y)
        test.reject(name,'online',lambda:checks.online(y,a['seed'],origin))
    def sample(x):return x['world']['por']['additional'][0]['samples'][-1][0]
    change('absolute-step',lambda x:x['world']['por']['additional'][0].update(step=99999))
    change('condition-key',lambda x:sample(x).update(key=0))
    change('quote-dropped',lambda x:x['world']['por']['additional'][0]['samples'][-1].pop())
    change('tape',lambda x:x['world']['tape'].__setitem__(1,99999))
    change('public-binding',lambda x:x['world']['audit_root_public'].update(deck=[]))
    change('end-step',lambda x:x['world'].update(steps=9999))
    for name,f in [('hp',lambda x:x['world']['settled'][0].update(hp=999)),
                   ('boundary',lambda x:x['world']['act2_milestones'].update(boss1={})),
                   ('resource',lambda x:x['world']['settled'][0].update(after=[]))]:
        y=orjson.loads(orjson.dumps(a));f(y)
        test.reject(name,'TRAIN',lambda:checks.actual(y,tr))
    # Internally consistent forged conditional witness can pass local checks.
    y=orjson.loads(orjson.dumps(a))
    r=sample(y)
    r['first_c']['board']['hp']+=1
    checks.online(y,a['seed'],origin);checks.actual(y,tr)
    test.record('plausible-alternate-board','sample-only',checks.signatures(y)!=checks.signatures(a))
    for tag in (fp,):
        d=T/tag/'b0'
        tasks,plan=gate.schedule(d);mode='TRAIN'
        orig=read(d/mode/'block.json')
        ver=orig['version']
        test.reject('mislabeled-'+tag,'reader',lambda:gate.admit(d/mode,ver,'FULL','benchmark'))
        for m in ['DEV','TRAIN']:
            x=read(d/m/'main'/gate.token(tasks[0])/'record.gz')
            test.reject('old-fixed-reader-'+m,'reader',lambda:spec.checkall(x,spec.config('P'),True))
        def tamper(what):
            z=copy.deepcopy(orig);c=z['rows'][0]['cost']
            if what=='coverage':z['audits'].clear()
            if what=='missing':c['train.requests']=0
            if what=='extra':c['quotes_jobs']=1
            gate.inspect(d/mode,ver,mode,tasks,plan,z['rows'],z['audits'])
        for what in ['missing','extra','coverage']:
            test.reject(what+'-'+tag,'block',lambda:tamper(what))
    # Controlled fork of the envelope. Use synthetic version only. No change to trusted parents.
    d=T/fp/'b0';plan=gate.schedule(d)[1];k=plan['random_only'][0]
    a=read(d/'TRAIN/main'/k/'record.gz');b=read(d/'TRAIN/audit'/k/'record.gz')
    rec.compare(a,b)
    p=folder/'fault';ver=sig(['injection',str(p)])
    c=copy.deepcopy(a);c['items'][0]['identity']['pricing']='0'*64
    put(p/'damaged.gz',c)
    test.reject('sampled-fault','old-FULL',lambda:rec.compare(c,b))
    gate.isolate(p,ver,'deliberate pricing witness corruption in isolated rehearsal')
    test.reject('block-halt','isolation',lambda:gate.clear(ver))
    test.reject('child-halt','isolation',lambda:gate.admit(p/'dependent',ver,'TRAIN','train'))
    test.reject('wrong-grade','reader',lambda:rec.check_identity(dict(a,actual='FULL'),a['issued'],'TRAIN',a['version']))
    put(p/'short.bin',(p/'damaged.gz').read_bytes()[:-7])
    test.reject('short-write','reader',lambda:rec.open_record(p,dict(bind(p/'damaged.gz',p),path='short.bin'),a['issued'],'TRAIN',a['version']))
    restored=read(d/'TRAIN/main'/k/'record.gz')
    rec.compare(restored,b)
    test.record('trusted-restore','new-version-only',sig(a)==sig(restored))
    result=dict(at=now(),passed=test.rows,cache=sentinel,ancestors=[fp],synthetic_halt=ver)
    put(folder/'regression.json',result)
    print(now(),len(test.rows),sentinel['warm']['create'])
if __name__=='__main__':
    assert sys.argv[1].replace('-','').isalnum()
    folder=HOME/'regression'/sys.argv[1]
    assert not folder.exists()
    regression(folder,*sys.argv[2:])
