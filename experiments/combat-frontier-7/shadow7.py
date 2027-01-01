"""Post-lock diagnostic. Collect unsent prices AFTER sealing the real answer.
It is impossible to act on the extra jobs. They cost extra and are not matched
timing observations. Compare all original orders, quotes and commitments."""
from hub7 import *
import truth7,f7_projector as engine
class Reader(engine.PhaseAware):
    def final(self,*args):
        original=super().final(*args)
        assert not hasattr(self,'recorded')
        self.recorded=dict(done=dict(original['done'],steps=list(self.steps)))
        assert self.recorded['done']['reason']in ('hold','contest')
        self.requests=self.plan()
        assert len(self.requests)==2
        return self.observe(0)
    def observe(self,index):
        depth,policy,n=self.requests[index]
        return self.more(self.population,n,depth,3+index,policy,224,1)
    def proceed(self,x):
        if not hasattr(self,'recorded'):return super().proceed(x)
        count=len(self.steps)-len(self.recorded['done']['steps'])
        if count==1:return self.observe(1)
        assert count==2
        output.append(dict(j=self.q['step'],probes=self.steps[-2:]))
        return self.recorded
def digest_path(w):
    return sig(truth7.stable([w[k]for k in ('search_log','settled','ov_end','status','tape','audit_root_public')]))
def run(folder,binary,n='0',reverse='0'):
    plan=checkpins('FROZEN')
    assert folder.startswith('shadow')and folder.isidentifier()and not (W/folder).exists()
    setup();guard(True)
    assert binary in plan['builds']
    engine.PhaseAware=Reader
    cfg=engine.version('Plan')
    assert plan['versions']['Plan']==cfg
    roster=panel('safety')
    if int(n):roster=roster[:int(n)]
    if int(reverse):roster=roster[::-1]
    cnt=0
    start=tick()
    pulse(folder,True)
    with closing(engine.launch(binary))as e:
        for i,(r,b)in enumerate(roster):
            output.clear()
            result=e.run(b,cfg)
            w=result['world'];logs=w['search_log']
            for l,item in zip([l for l in logs if 'focus'in l.get('f6',{}).get('result7',{})],output,strict=True):
                z=l['f6']['result7']
                assert item['j']==l['step']
                assert len(l['f6']['network7'])==len(z['steps'])+2
                item['clocks']=l['f6']['network7'][-2:]
            cnt+=len(output)
            log(W/folder/(r['id']+'.gz'),dict(sha=digest_path(w),rows=output))
            if not i%16:print(i,cnt,flush=True);pulse(folder)
        log(H/'jobs'/(folder+'.json'),dict(n=len(roster),reverse=reverse,elapsed=tick()-start,
            cases=[r['id']for r,b in roster],version=binary,clock=pulse(folder),roots=cnt,
            sha=digest(X/'shadow7.py'),identity=e.identity()))
    print(len(roster),cnt)
def verify(folder,other=''):
    from evidence7 import check_stage
    info=get(H/'jobs'/(folder+'.json'))
    assert info['sha']==digest(X/'shadow7.py')
    if other:
        back=get(H/'jobs'/(other+'.json'))
        assert info['cases'][::-1]==back['cases'] and info['version']!=back['version']and info['sha']==back['sha']
    tally=Counter();peak=0.;watched=0
    for j,key in enumerate(info['cases']):
        a=get(W/folder/(key+'.gz'))
        live=get(W/'final/Plan'/(key+'.gz'))
        w=live['result']['world']
        assert digest_path(w)==a['sha'],key
        if other:
            rev=get(W/other/(key+'.gz'))
            assert a['sha']==rev['sha']and len(a['rows'])==len(rev['rows'])
            assert [[r['j'],r['probes']]for r in a['rows']]==[[r['j'],r['probes']]for r in rev['rows']]
        rows=[l for l in w['search_log'] if 'focus'in l.get('f6',{}).get('result7',{})]
        for row,col in zip(rows,a['rows'],strict=True):
            z=row['f6']['result7'];logJ=row['step'];words=row['f6']['offer']['words']
            assert logJ==col['j']
            n=sum(v is not None for v in z['prior']);m=min(n,3)
            for t,k in enumerate((6,4)):
                stage=col['probes'][t];job=stage['job'];ids=job['indices']
                assert len(job['keys'])==round(k*n/m)
                assert job['policy']==(14 if t==0 else 0)and job['depth']==3*t
                assert ids==[i for i,v in enumerate(z['prior'])if v is not None]
                fam,values=check_stage(stage,t+2,col['clocks'][t],words,live['cfg'],logJ,{'bag':[]},tally)
                assert fam==3+t
                if len(z['steps'])>2:
                    old=z['steps'][2+t]
                    assert old['job']['keys']==job['keys']
                    for i,v,ev in zip(z['focus'],old['values'],old['evidence'],strict=True):
                        assert v is not None and values[i]is not None
                        peak=max(peak,abs(v-values[i]));watched+=1
                        for x,y in zip(ev,stage['evidence'][ids.index(i)],strict=True):
                            assert {a:b for a,b in x.items()if a!='score'}=={a:b for a,b in y.items()if a!='score'}
                            assert abs(x['score']-y['score'])<.001
        if not j%30:print(j,tally['samples'],flush=True)
    assert peak<.001
    print(tally,peak,watched)
    if info['n']==157 and other:
        log(H/'jobs/shadowCheck.json',dict(first=folder,second=other,tally=tally,original=watched,maxDifference=peak))
output=[]
if __name__=='__main__':dict(run=run,check=verify)[sys.argv[1]](*sys.argv[2:])
