"""Instrumentation and deliberate interruption. Never used for treatment times."""
from compileactive import setup,once,build
from hostactive import *
def instrument():
    v=setup()
    w=once(v['wide12.rs'],'pub struct Store{','pub struct Store{pub audit_cx:[u128;2],')
    w=once(w,'Store{mid_ss:', 'Store{audit_cx:[0;2],mid_ss:')
    w=once(w,'let start=self.fronts.len();','let watch_cx=Instant::now();let start=self.fronts.len();')
    w=once(w,'Ok(start..self.fronts.len())','self.audit_cx[0]+=watch_cx.elapsed().as_nanos();Ok(start..self.fronts.len())')
    v['wide12.rs']=w
    x=once(v['math12.rs'],'self.finish_d(index);','''self.finish_d(index);
    if let Some(p)=self.pool12.as_mut(){p.audit_cx[1]=timer.elapsed().as_nanos()-elapsed;}''')
    x=once(x,'let stats=crate::json!({"ss":q.note_ss,','let stats=crate::json!({"audit_cx":pool.audit_cx,"ss":q.note_ss,')
    x=once(x,'if self.expand(id,m).is_none(){','if (count==1&&opt_d("BREAK_CX",0)==1)||self.expand(id,m).is_none(){')
    v['math12.rs']=x
    return v
def record(tag):
    with ExitStack()as stack:
        hosts={m:stack.enter_context(closing(Wide(tag)))for m in ('floor','same','reduced')}
        for r in group_points('t'):
            p='profile/'+r['key']+'.gz'
            if (OUT/p).exists():continue
            ref=get('calibrate/'+r['key']+'.gz')['runs'][0]
            out={}
            with options('same',False,12):
                for m,f in [('floor',1500),('same',58000),('reduced',16000)]:
                    z=runq(hosts[m],message(r),r,fuel=f)
                    assert project(z['s'])==project(ref[m]['s'])
                    out[m]=z
            save(p,orjson.dumps(out))
def interrupt(tag):
    cnt=0
    for key in get('questions.json')['keys']:
        d=get('catalog/'+key+'.gz');r=d['r'];o=order(d['record']['s'])
        if not o:continue
        jobs=[j for j in o['table']if not j[3][1] and j[-1][2]>=2]
        if not jobs:continue
        job=jobs[0];slot=job[0]
        dest='rollback/'+key+'.gz'
        if not (OUT/dest).exists():
            runs=[]
            q=message(r)
            for flag in ('0','1','0'):
                os.environ['BREAK_CX']=flag
                with options('fork:'+str(slot),True,48),closing(Wide(tag))as host:
                    runs.append(runq(host,q,r))
                del os.environ['BREAK_CX']
            a,b,c=[v['s']for v in runs]
            assert project(a)==project(c)
            t=order(b)
            assert t['before']==t['after']and t['paid'][0:2]==[False,1]and t['paid'][2]>0
            assert order(a)['paid'][0]and order(a)['hit']==order(c)['hit']
            stop=get('medium/'+key+'.gz')['runs']['stop']['s']
            assert all(b[z]==stop[z]for z in ['j','risk','menu','columns'])
            save(dest,orjson.dumps(dict(slot=slot,runs=runs)))
            info('rollback checked',key,t['paid'])
        cnt+=1
        if cnt==3:break
    assert cnt==3
if __name__=='__main__':
    cmd,tag=sys.argv[1:]
    if cmd=='build':build(tag,instrument())
    else:dict(run=record,interrupt=interrupt)[cmd](tag)
