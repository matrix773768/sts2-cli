from run import *
import train as fw2
from credit import update

def read_both(path,scale,episodes,mode):
    data=original_read(path,scale,episodes,mode)
    off=0
    for task,n in episodes:
        if task=='C':outside_gae(data[off:off+n])
        off+=n
    return data
original_read=fw2.read
fw2.read=read_both
def preflight():
    model,opt,cp=init(SOURCE)
    runner=Runner(ENGINE,WORK/'pilot',3)
    model.export(runner.weights)
    result={}
    for task in ('A','C'):
        rows=[]; start=time.monotonic()
        for off in range(0,160,20):
            batch,_=runner.collect(runjobs(84500000+off,20,'stochastic',task))
            rows.extend(map(compact,batch))
        result[task]=dict(**summarize(rows),wall_s=time.monotonic()-start)
        save_gz(HERE/f'pilot-{task}.gz',rows)
        assert all(r['status'] in VALID or 'Unresolved' in r['status'] for r in rows)
        for r in rows:
            assert r['boss_pass']==list(range(1,1+len(r['boss_pass'])))
            assert (r['status']=='Victory')==(4 in r['boss_pass'])
            for act,cl,id,loss,pre,post,win in r['skips']:
                assert (loss<pre)==win and (post>0)==win
        print(task,result[task],flush=True)
    batch,data=runner.collect(runjobs(84600000,4,'sample','C')+runjobs(84600004,4,'sample'),True)
    result['ppo']=update(model,opt,data,2.5)
    assert math.isclose(sum(r['components'][0] for r in batch if r['status'] in VALID)+sum(sum(r['components'][1:]) for r in batch if r['status'] in VALID),sum(d[7] for d in data),abs_tol=1e-5)
    write(HERE/'pilot.json',result)
if __name__=='__main__':preflight()
