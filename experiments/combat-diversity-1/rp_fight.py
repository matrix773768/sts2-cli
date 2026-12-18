"""Frozen W rollout + independent actual/inner proofs + uninstrumented retrace + passive replay."""
from entrance import *
from observe import paths
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import gc
def setup():
    global arena,nv,paired,pre,observer,slot,account
    import arena,paired
    from monitoring import own_account
    account=own_account;nv=arena.nv
    work=Z/'work'/f'{os.getpid()}-{time.time_ns()}';work.mkdir(parents=True)
    slot=work/'request';slot.write_bytes(b'null')
    os.environ['CD1_SLOT']=str(slot)
    arena.runtime=lambda:work
    arena.engines=lambda:(binary('rep22_act2_1'),binary('rep22_act2_proof'))
    class Trace(arena.Trace):
        def __init__(self):
            self.p=subprocess.Popen([str(binary('retrace'))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    arena.Trace=Trace
    arena.setup({W:WEIGHT['ckpt']});assert nv.LAB.ids[W]==WEIGHT['hash']==arena.tensor_id(nv.LAB.lanes[W].sc.model)
    # Retain native stop status and the action tape if the strict checker rejects a fight.
    original=nv.isolated
    def capture(root,treatment):
        answer=original(root,treatment)
        nv.last_answer=answer
        return answer
    nv.isolated=capture
    pre=Pipe('preflight');observer=Pipe('witness')
def meter():
    return arena.cpu()+account(pre.p._handle)[0]+account(observer.p._handle)[0]
def job_for(q,first):
    p=first['entry'];a=first['fields'];b=first['opening'];prefix=[] if q['standard'] else q['prefix']
    f=dict(room='Boss',enc=a['enc'][0],boss=2,floor=p['floor'])
    j=dict(nv.fight_job(q['seed'],prefix,f),act=2)
    return dict(job=j,seed=q['seed'],prefix=prefix,room='Boss',start=len(prefix),public=p,opening=b,
        actual=dict(entry_hp=b['hp'],before=[b['max_hp'],p['gold'],p['relics'],p['potions']]))
def run(t):
    safe()
    dest=Z/t['stage']/'worlds'/(t['unit']+'.json.gz')
    if dest.exists():
        old=obj(dest);assert old['assignment']==t
        return pin(dest),old['status']
    begin=time.perf_counter();initial=meter()
    packet=dict(assignment=t,status='loader',started=False)
    try:
        q,m,first=validate(t,pre);slot.write_bytes(packed(q))
        r=job_for(q,first)
        packet.update(source=m,pre=first,status='W',started=True,init_ns=meter()-initial)
        if t['stage']=='pilot':assert sig(first) in read(Z/'pilot-open.json')['roots'][t['arm']]
        nv.last_answer=None
        ans=arena.battle(r,W)
        packet.update(answer=ans,status='observer')
        w=ans['world'];a=w['audit_root_public']
        assert a==dict(board=first['opening'],menu=first['legal'],masked=first['mask'],deck=first['entry']['deck'])
        assert ans['tensor']==WEIGHT['hash'] and ans['certified']
        assert all(k.startswith(W+'/2/Boss/') for k in ans['lanes'])
        assert all(x['verified'] for b in ans['info']['b_receipts'] for x in b['samples'])
        tw=meter()
        msg=dict(seed=q['seed'],prefix=r['prefix'],tape=w['tape'],paths={str(v['step']):paths(v) for v in w['search_log']})
        trace=observer.ask(msg)
        packet.update(trace=trace)
        assert 'failure' not in trace and trace['root']==first
        f,=w['settled']
        assert trace['end']==w['ov_end'] and trace['death']!=f['win']
        assert [[i,row['raw'],row['name']] for i,row in enumerate(trace['rows'])]==f['actions']
        assert [[i,b] for i,row in enumerate(trace['rows']) for b in row['cs']]==f['cs']
        assert all(r['events'].count('C')==len(r['cs']) for r in trace['rows'])
        packet.update(witness_ns=meter()-tw,status='FULL')
    except Exception:
        if packet['status']=='W' and getattr(nv,'last_answer',None):packet['partial']=nv.last_answer
        packet['failure']=traceback.format_exc()[-2600:]
        print(t['unit'],packet['status'],packet['failure'][-650:],flush=True)
        if t['stage']=='pilot':
            put(Z/'issues'/f"{t['unit']}-{time.time_ns()}.json.gz",packet)
            raise
    packet.update(cpu_ns=meter()-initial,seconds=time.perf_counter()-begin)
    return put(dest,packet),packet['status']
def main(stage):
    safe();design=read(Z/'design.json')
    if stage=='pilot':tasks=design['pilot']
    else:
        assert stage=='main'
        lock=read(Z/'lock.json')
        for k,h in lock['programs'].items():assert sha(D1/k)==h
        for ref in lock['binaries'].values():open_pin(ref)
        tasks=load(lock['dispatch'])
    start=time.perf_counter();out=[];cnt=Counter();times={}
    for name in ['rep22_act2_1','rep22_act2_proof','witness']:binary(name)
    with ProcessPoolExecutor(design['workers'],initializer=setup) as pool:
        for lo in range(0,len(tasks),96):
            if stage=='main' and (now()>STOP-timedelta(seconds=75) or free()<106500000000):break
            batch=tasks[lo:lo+96]
            batch_file=Z/stage/'issued'/f'{lo:05}.json'
            stable(batch_file,batch)
            for f,status in pool.map(run,batch):
                out.append(f);cnt[status]+=1
                k=len(out)
                if k in (1,6,18,48,len(tasks)) or k%96==0:
                    times[str(k)]=time.perf_counter()-start
                    print(stage,k,round(times[str(k)],2),dict(cnt),round(free()/1e9,2),flush=True)
            if cnt.total()-cnt['FULL']>5:break
    replay=time.perf_counter()
    if stage=='pilot':
        for p in out:
            item=load(p);assert item['status']=='FULL'
    print(put(Z/stage/'worlds.json',dict(refs=out,counts=cnt,times=times,wall=time.perf_counter()-start,readback=time.perf_counter()-replay,
            planned=len(tasks),size=sum(f['bytes'] for f in out))),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
