"""Read complete trusted local state from disk; never resume optimization."""
from weights import *
def verify():
 gate=codecheck('freeze')
 import pretrain
 hist=[];nf=0
 for k,h in gate['models'].items():assert fh(D/k)==h
 for j in range(gate['ns']):
  base=js('pre-pretrain%d.json'%j);endpoints={}
  for a in 'FG':
   prior=None
   for phase in range(9):
    f=ckpt('pre','pretrain',j,a,phase);p=read(f);nf+=1
    assert p['seed']==SEEDS[j]and p['phase']==phase
    assert p['step']*8==phase*p['total']and p['cursor']==p['step']*BATCH
    assert set(p['rng'])=={'py','np','cuda','cpu'}and p['normalization']=='visible task only'
    assert p['history']==base[a]['history'][:phase+1]and p['dev']==base[a]['dev'][:phase+1]
    dose,kind=pretrain.tuition(prior,p['history'],a)
    assert p['course']==dose and p['decision']==kind;prior=dose
    m=Analyzer();m.load_state_dict(p['net'])
    assert digest(m)==p['model_hash']
    state=p['optimizer']['state']
    if phase:
     assert state and all(float(v['step'])==p['step']for v in state.values())
     assert p['log'][-1]['step']==p['step']
    else:
     assert not state
     if a=='F':init=p['model_hash']
     assert init==p['model_hash']
    if phase==5:assert p['first_hash']==base[a]['repeat']
    hist.append(dict(seed=SEEDS[j],arm=a,stage='pre',position=phase,step=p['step'],seen=p['cursor'],base=p['model_hash'],adapter='',digest=fh(f)))
   endpoints[a]=p['model_hash'];assert endpoints[a]==base[a]['model_hash']
  for dose in codecheck('plan')['doses'][1:]:
   trials=[]
   for arm in 'DFG':
    f=ckpt('adapt','pretrain',j,arm,dose);p=read(f);d=p['result'];trials.append(d);nf+=1
    assert p['cursor']==dose*16 and p['step']==dose*16//64
    assert len(p['losses'])==p['step'] and set(p['rng'])=={'py','np','cuda','cpu'}
    assert all(float(v['step'])==p['step']for v in p['optimizer']['state'].values())
    w=Adapter();w.load_state_dict(p['adapter'])
    assert digest(w)==d['end_head']==p['head_hash']
    if arm=='D':
     m=Analyzer();m.load_state_dict(p['net'])
     assert digest(m)==p['model_hash']==d['end_base']and d['start_base']==init
    else:
     assert 'net'not in p and d['start_base']==d['end_base']==p['model_hash']==endpoints[arm]
    hist.append(dict(seed=SEEDS[j],arm=arm,stage='transfer',position=dose,step=p['step'],seen=p['cursor'],base=p['model_hash'],adapter=digest(w),digest=fh(f)))
   assert len({(q['order'],q['updates'],q['start_head'])for q in trials})==1
 table('checkpoints',hist);print(now(),nf)
if __name__=='__main__':
 with job('state-restore'):verify()
