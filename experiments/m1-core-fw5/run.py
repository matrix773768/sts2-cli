from pathlib import Path
import argparse, collections, gzip, json, math, random, shutil, sys, time
import numpy as np
import torch

HERE=Path(__file__).resolve().parent
WORLD=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'m1-core-fw4a'))
from guarded_train import assess
from train import Runner,Policy,job,save_gz,digest,atomic_save
from credit import outside_gae
SOURCE=HERE.parent/'m1-core-fw4b/best.pt'
ENGINE=WORLD/'fw5-build/target/release/fw5.exe'
WORK=WORLD/'fw5-work'
VALID={'Victory','Death'}
torch.set_num_threads(1)
def write(p,obj):
    p.write_text(json.dumps(obj,indent=1,allow_nan=False),encoding='utf8')
def init(path):
    cp=torch.load(path,map_location='cpu',weights_only=False)
    model=Policy()
    model.load_state_dict(cp['model'])
    opt=torch.optim.Adam(model.parameters(),lr=.002)
    opt.load_state_dict(cp['optimizer'])
    if path==SOURCE:
        assert (cp['state']['total'],cp['state']['update'])==(22790325,5440)
        with torch.no_grad():
            model.head[2].copy_(model.head[1])
            for buf in opt.state[model.head].values():
                if buf.shape==model.head.shape:buf[2].copy_(buf[1])
    return model,opt,cp
def compact(r):
    e=r.get('end',{})
    r['end']={k:e.get(k) for k in ('phase','hp','max_hp','gold','relics','deck','potions')}
    return r
def runjobs(seed,n,mode,task='A'):
    return [dict(job(seed+i,seed+i+43810,task,mode=mode),contract='repair') for i in range(n)]
def summarize(rows):
    n=len(rows); statuses=collections.Counter(r['status'] for r in rows)
    battles=[f for r in rows for f in r.get('fights',[])]
    accounting=collections.Counter()
    for r in rows:
        for skip,resource in zip(r.get("skips",[]),r.get("skip_resources",[])):
            act,tier,enc,loss,before,after,won=skip
            accounting["settled"]+=1
            accounting["lethal"]+=int(not won)
            accounting["gross_requested_hp"]+=loss
            accounting["net_hp_change"]+=after-before
            accounting["post_loss_hp_recovered"]+=after-max(0,before-loss)
            for name,idx in (("max_hp",0),("deck_size",2),("potion_count",4),("gold",6)):
                accounting[name+"_delta"]+=resource[idx+1]-resource[idx]
    return dict(surrogate_resource_totals=dict(accounting),n=n,status=dict(statuses),victories=statuses['Victory'],
        reaches=[sum(r.get('act',0)>=i for r in rows) for i in (2,3)],
        stages=[[sum(i in r.get('boss_seen',[]) for r in rows),sum(i in r.get('boss_pass',[]) for r in rows)] for i in range(1,5)],
        mean_floor=np.mean([r.get('floor',0) for r in rows]),attempted=sum(len(r['actions']) for r in rows),
        valid=sum(len(r['actions']) for r in rows if r['status'] in VALID),
        outside=sum(len(r['actions'])-r.get('counts',{}).get('Combat',0) for r in rows if r['status'] in VALID),
        boss_steps=[sum(f[7] for r in rows if r['status'] in VALID for f in r['fights'] if f[2]==i) for i in range(1,5)],
        real_normal=sum(f[7] for r in rows if r['status'] in VALID for f in r['fights'] if f[1] in ('Weak','Normal')),
        reward=np.sum([r['components'] for r in rows if r['status'] in VALID],axis=0).tolist(),
        hp_cost={k:[len(a),np.mean(a)] for k in ('Weak','Normal','Elite','Boss') if (a:=[f[4]-f[5] for f in battles if f[1]==k])},
        potions=sum(f[6] for f in battles),skipped=sum(len(r.get('skips',[])) for r in rows))
def eval_model(label,path):
    model,_,_=init(path)
    runner=Runner(ENGINE,WORK/label,4)
    model.export(runner.weights)
    out={}
    for mode,n,seed in [('greedy',1024,84300000),('stochastic',512,84400000)]:
        rows=[]; start=time.monotonic()
        jobs=runjobs(seed,n,mode)
        for off in range(0,n,64):
            batch,_=runner.collect(jobs[off:off+64])
            rows.extend(map(compact,batch))
        save_gz(HERE/f'{label}-{mode}.json.gz',rows)
        out[mode]=dict(**summarize(rows),wall_s=time.monotonic()-start)
        write(HERE/f'{label}.json',out)
        print(label,mode,out[mode],flush=True)
if __name__=='__main__':
    label=sys.argv[1]
    eval_model(label,SOURCE if label=='initial' else HERE/label/'latest.pt')
