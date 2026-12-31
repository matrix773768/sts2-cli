"""Same-query reversal, hidden resalting, cold survey reconstruction and ablation."""
from bench4 import *
from edition4 import F,TAG,CONFIG
def replay(mode):
    population=dev()
    d=W/mode;guard(True)
    with closing(Client(TAG,d/f'trace-{time.time_ns()}.log'))as h:
        for j,r in enumerate(population):
            orig=get(W/f'field/F-{j}.gz')['result']
            dst=d/f'{j}.gz'
            if dst.exists():continue
            q=request(r,F)
            if mode in ('forward','back'):
                q.update(paired=True,back=mode=='back')
            elif mode=='rebuild':
                if j not in [0,1,8,9,13,20,33,36,42]:continue
                q.update(rebuild=True,check=True)
                if j==33:q['detail_at']=0
            elif mode=='secret':q.update(check=True)
            elif mode=='deletion':
                q.update(options=dict(F,fade=True),stop=1)
                if j==33:q['detail_at']=0
            else:raise KeyError(mode)
            y=measure(h,q);record(dst,dict(j=j,result=y,protocol=mode,when=now()))
            assert 'error'not in y,y.get('error')
            if mode!='deletion':
                assert y['tape']==orig['tape']and y['settled']==orig['settled']
                for u,v in zip(y['log'],orig['log'],strict=True):
                    for k in ['work','rank','value','a','state']:
                        assert u[k]==v[k],(j,k)
                    for k in u['ledger']:
                        if k!='ns':assert u['ledger'][k]==v['ledger'][k],(j,k)
                    if mode=='back':
                        pass
            else:assert [x[0]for x in orig['log'][0]['rank']]==[x[0]for x in y['log'][0]['rank']]
            print(j,mode,len(y['tape']),round(y['request']/1e6),flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:replay(m)
