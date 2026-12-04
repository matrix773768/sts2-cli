"""Run bounded night stages without depending on the interactive client."""

import subprocess
import sys
import time

from contract import CONFIRM, HERE, OUT, REPO, read, write
from h_runtime import p
from fv_panel import comparison


STATE=OUT/'campaign-state.json'


def save(**values):
    data=read(STATE) if STATE.exists() else {}
    data.update(values,at=time.time())
    write(STATE,data)
    print({k:v for k,v in values.items()},flush=True)


def program(command):
    return [sys.executable,'-X','utf8',str(HERE/'night_host.py'),*map(str,command)]


def run(*command):
    print('start',command,flush=True)
    result=subprocess.run(program(command),cwd=REPO).returncode
    data=read(STATE) if STATE.exists() else {}
    completed=data.get('commands',[])
    completed.append(dict(command=command,exit=result,at=time.time()))
    save(commands=completed)
    return result==0


def parallel_run(programs):
    active=[(cmd,subprocess.Popen(program(cmd),cwd=REPO)) for cmd in programs]
    result={}
    for cmd,p in active:
        result[cmd]=p.wait()==0
    data=read(STATE) if STATE.exists() else {}
    items=data.get('commands',[])
    for cmd,success in result.items():items.append(dict(command=cmd,exit=0 if success else 1,at=time.time()))
    save(commands=items)
    return result


def ready(fname):
    p=OUT/fname
    return p.exists() and read(p).get('complete')


def pending():
    while not all(ready(x) for x in ('r-fit-1024.json','v-fit-16384.json')):
        if time.time()>CONFIRM-2*3600:raise RuntimeError('H1 initial fit prerequisite unavailable')
        time.sleep(20)


def dev(stage):
    return read(OUT/f'battle-{stage}.json')


def evaluate_current(tag,r,v,n=80):
    if run('evaluate','develop',tag,r,v,n):return dev(tag)
    return None


def base_evidence(a,r,v):
    rt=read(OUT/f'r-fit-{r}.json')
    vt=read(OUT/f'v-fit-{v}.json')
    fixed=rt['curve'][0]['dev']['rmse']
    now=rt['selected']['dev']['rmse']
    r_fit=(fixed-now)/fixed
    v_fit=vt['curve'][0]['dev']['all']['rmse']-vt['best']['dev']['all']['rmse']
    pairs={k:comparison(a,k,'A') for k in (f'R{r}',f'V{v}')}
    return dict(r_prediction_fraction=r_fit,v_rmse_gain=v_fit,results=pairs,
                r_more=r_fit>=.08 and pairs[f'R{r}']['hp']['mean']>=-.22,
                v_more=v_fit>=.10 and pairs[f'V{v}']['hp']['mean']>=-.22)


def keep_new(old,new,old_key,new_key):
    baseline=comparison(old,old_key,'A')
    expanded=comparison(new,new_key,'A')
    return expanded['hp']['mean']>baseline['hp']['mean'] and expanded['win']['mean']>=-.01


def main():
    save(stage='waiting H1 results')
    pending()
    save(stage='H1 development')
    first=evaluate_current('h1',1024,16384)
    if first is None:raise RuntimeError('H1 development blocked')
    evidence=base_evidence(first,1024,16384)
    f=read(OUT/'f-development.json') if (OUT/'f-development.json').exists() else None
    save(stage='H2 admission',h1=evidence,
         F=dict(action='stop after conditional L1',best=f['fit_table'] if f else None,
                contract='Advance only with stable positive selection at meaningful scale for cost.'))
    r,v=1024,16384
    ok_r=False;ok_v=False
    work=[]
    if evidence['r_more'] and time.time()<CONFIRM-100*60:
        work.append(('reveal','produce','r_train',4480,4096))
    if evidence['v_more'] and time.time()<CONFIRM-90*60:
        work.append(('value','collect','v_train',65536,14))
    if work:
        save(stage='H2 experience production',requested=work)
        status=parallel_run(work)
        ok_r=any(ok and c[0]=='reveal' for c,ok in status.items())
        ok_v=any(ok and c[0]=='value' for c,ok in status.items())
    work=[]
    if ok_r:work.append(('reveal','fit',4096,224,4096))
    if ok_v:work.append(('value','fit',65536,1024,16384))
    if work:
        save(stage='H2 fit',requested=work)
        status=parallel_run(work)
        for c,success in status.items():
            if success and c[0]=='reveal' and ready('r-fit-4096.json'):r=4096
            if success and c[0]=='value' and ready('v-fit-65536.json'):v=65536
    second=None
    if (r,v)!=(1024,16384):
        save(stage='H2 development',R=r,V=v)
        second=evaluate_current('h2',r,v)
    if second is not None:
        if r!=1024 and not keep_new(first,second,'R1024',f'R{r}'):r=1024
        if v!=16384 and not keep_new(first,second,'V16384',f'V{v}'):v=16384
    else:r,v=1024,16384
    # Higher inventory is authorized only after its matched development trend and cost justify it.
    extra=[]
    if second and r==4096 and time.time()<CONFIRM-150*60:
        x=comparison(second,'R4096','A')['hp']
        if x['mean']>=.16 and x['ci95'][0]>=-.12:
            extra.append(('reveal','produce','r_train',8192,8192))
    if second and v==65536:
        vt=read(OUT/'v-fit-65536.json')
        smaller=read(OUT/'v-fit-16384.json')
        a=vt['best']['dev']['all']['rmse'];b=smaller['best']['dev']['all']['rmse']
        x=comparison(second,'V65536','A')['hp']
        wall=read(OUT/'v-v_train-65536.json')['wall']
        projection=wall*4.2+90*60
        if b-a>=.06 and x['mean']>=.15 and x['ci95'][0]>=-.12 and time.time()+projection<CONFIRM:
            extra.append(('value','collect','v_train',262144,14))
    if extra:
        save(stage='larger gated inventory',requested=extra)
        status=parallel_run(extra)
        bigger=[]
        for c,passed in status.items():
            if passed and c[0]=='reveal':bigger.append(('reveal','fit',8192,224,6144))
            if passed and c[0]=='value':bigger.append(('value','fit',262144,1024,16384))
        if bigger:
            status=parallel_run(bigger)
            rr,vv=r,v
            for c,passed in status.items():
                if passed and c[0]=='reveal' and ready('r-fit-8192.json'):rr=8192
                if passed and c[0]=='value' and ready('v-fit-262144.json'):vv=262144
            if (rr,vv)!=(r,v):
                extended=evaluate_current('h2-scale',rr,vv)
                if extended:
                    if rr!=r and keep_new(second,extended,f'R{r}',f'R{rr}'):r=rr
                    if vv!=v and keep_new(second,extended,f'V{v}',f'V{vv}'):v=vv
    save(stage='freeze selected development identities',R=r,V=v)
    final='h1' if (r,v)==(1024,16384) else 'preseal'
    if final!='h1' and evaluate_current(final,r,v) is None:final='h1'
    if not run('evaluate','seal',final):raise RuntimeError('Could not seal confirmation')
    save(stage='independent confirmation',development=final)
    # Offline R diagnostics use witnessed roots independently of advancement to live confirmation.
    if time.time()<CONFIRM-40*60:
        if run('reveal','seal-offline',256) and run('reveal','produce','r_offline',320,256):
            run('reveal','offline',256)
    run('evaluate','hold')
    run('evaluate','acts')
    save(stage='research workers completed')
    run('report')


if __name__=='__main__':
    main()
