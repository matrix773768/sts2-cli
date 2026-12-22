from base import *
from settings import *
def select():
 stream=codecheck('streams');codecheck('issued-pilot')
 assert not path('public',names('dev')[0]).exists()and not path('public',roster('main')[0]).exists()
 assert protect()==js('baseline.json')['protection']
 pilot=js('pilot-gpu.json');e=js('parent-test.json');v=readtab('audit-pilot0')[0]
 assert e['changes']==0 and all(max(z)<2.e-4 for z in pilot['controls'].values())
 assert int(v['answers'])==64 and int(v['differences'])>0 and int(v['changed'])>0
 c=js('cpu-shared.json');g=js('gpu-shared.json');solo=js('gpu-trial.json')
 a=max(y['start']for y in c['work']);b=min(y['start']+y['seconds']for y in c['work'])
 overlap=min(b,g['start']+g['seconds'])-max(a,g['start']);assert overlap>6
 check=js('warm-verification.json')
 rows=js('pre-pilot0.json');r=rows['F']['log']+rows['G']['log']
 step=max(np.mean(g['passes'][1:])/8,sum(x['train']for x in r)/128)
 gen=sum(x['labels']for x in r)/128
 qps=c['qps'];speed=check['seconds']/check['answers']
 replay=js('cpu-pilot-cold-0.json')['time']/js('cpu-pilot-main-0.json')['time']
 free=safety()['disk'];done=elapsed();est={};chosen=None
 engineering=675;closing=720
 for k,(n,ne,per,ns,qa)in TIERS.items():
  questions=ne*4*per;total=2*n*ns
  stages=dict(pretraining=total/BATCH*(step+.6*gen)+38+ns*22,
   setup_fit_and_dev=100+31*ns+128*len(LEVELS)*len(DOSES)/qps,
   analyze_and_gpu=65+qa*2*ns*45*step/(BATCH*2.7),
   main=questions/qps+55,full_cold=questions/qps*max(1,replay)+52,
   verification=questions*4*ns*speed/4+ne*check['inclusive'][-1]/4+115)
  machine=sum(stages.values())
  needed=done+engineering+1.25*machine+closing
  disk=2.1e9+total*1250+questions*120000
  est[k]=dict(seconds=needed,steps=stages,machine=machine,peak_bytes=disk)
  if needed<7200 and free-disk>112e9:chosen=k
 assert chosen
 n,ne,per,ns,qa=TIERS[chosen]
 obj=dict(at=now(),elapsed=done,tier=chosen,npre=n,ne=ne,per=per,ns=ns,qa=qa,seeds=list(SEEDS[:ns]),
  raw=dict(qps=qps,pre_step=step,label_step=gen,per_audit=speed,overlap=overlap,cold_factor=replay,
    disk=free,vram=g['meta']['max_allocated'],peak_process=max(w['end']['peak']for w in log('events')if 'end'in w)),
  engineering=engineering,closing=closing,estimates=est,doses=list(DOSES),levels=list(LEVELS),threads=1,workers=4,
  alternatives='Before issue only. If risk exceeds remaining budget, discard secondary dose curves first then use the next lower prefix of tier and identities; keep paired exposure, 1024 new target tasks and all four arms. Once issued: no rerouting or reselection. If forced to close early, original prefix of whole environments only; not confirmatory.',
  files=filegroup('base.py PROTOCOL.md DESIGN.md streams.json issued-pilot.json settings.py worlds.py synth.py analyzer.py weights.py pretrain.py transfer.py routing.py answer.py judge.py examiner.py pilot-gpu.json pre-pilot0.json parent-test.json cpu-trial.json gpu-trial.json cpu-shared.json gpu-shared.json warm-verification.json plan3.py trial.py joint.py')|js('baseline.json')['files'])
 signed('plan',obj)
 print(now(),chosen,[(k,round(v['seconds']/60,2))for k,v in est.items()],obj['raw'])
if __name__=='__main__':
 with job('plan'):select()
