"""Freeze all inputs, recipes, selection and principal statistics before dispatch."""
from workload import *
from learn import readfit,loadmodel
def freeze():
 plan=codecheck('plan')
 assert js('base.json')['base']==protected()and not (D/'submit').exists()and not (D/'pred').exists()
 assert js('fit-proof.json')['models']==len(readtab('training'))
 issued=js('issued.json')
 assert issued['plan']==fh('plan.json')and issued['generator']==fh('issue.py')
 assert js('fitted.json')['fit']==fh('learn.py')
 for seed in SEEDS:
  a=readfit(seed)
  for k in a['index']:
   for m in SYM:loadmodel(a,k,m)
 net={}
 for a in NN:
  for _,l,u,_,_ in workloads(False):
   f=network_path(a,l,u)
   net[f.relative_to(P).as_posix()]=fh(f)
 jobs={};counts={}
 for symbol in (False,True):
  seq=list(workloads(symbol));assert len(set(seq))==len(seq)
  name='symbol' if symbol else 'neural'
  jobs[name]=seq
  counts[name]=sum(128 if k=='prior32' else issued['panels'][k]['n']for k,l,u,b,m in seq)
 for panel,values in issued['panels'].items():
  for k,t in [('call','public'),('prompts','queries'),('vault','truth')]:assert fh(D/k/(panel+'.gz'))==values[t]
 files=filegroup('plan.json plan.sha256 local.py execute.py workload.py freeze.py register.py issue.py corpus.py learn.py crossfit.py propose.py runner.py judge.py metrics.py issued.json fitted.json fit-proof.json teaching.json base.json tables/training.csv tables/first.csv tables/exclusion.csv tables/expressibility.csv DESIGN.md')|js('base.json')['kit']
 signed('freeze',dict(at=now(),plan=fh('plan.json'),files=files,weights=net,models=js('fitted.json')['models'],work=jobs,perseed=counts,auxiliary='independent reimplementation and descriptive diagnostics written while blinded, lock separately before result access',meter='variant sheets use independent VM, share only identical complete symbolic program sheets; exact sealed cold replay all packets'))
 print('freeze',fh('freeze.json'),len(net),counts)
if __name__=='__main__':
 with job('freeze'):freeze()
