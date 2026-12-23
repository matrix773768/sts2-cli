"""Read-only configuration selector. Never creates runs, credentials or identities."""
from pfbase import *
from pfhost import topology
PRESETS={'default':cfg(),'reference':cfg(P=6),'candidate':cfg(P=8,q=3,buffer=2)}
def select(choice='default'):
 if choice=='recommended':
  result=read(X/'audit.json')
  assert result['review']=='PASS'and result['training']==0
  choice=result['recommend']
 c=check_cfg(dict(PRESETS[choice]))
 if c['P']or c['E']:
  from pfhost import topology
  assert topology()['cpu']==read(X/'identity.json')['home']['cpu']
 return dict(name=choice,config=c,fingerprint=sig(c),slots=[mask(c,i)for i in range(c['r'])],batch=128,
     safety=dict(free_stop=110000000000,hard_floor=100000000000,available_ram=3900000000,ac=1),
     eligibility='PERF-only, no training or deployment authorization')
if __name__=='__main__':print(json.dumps(select(*sys.argv[1:]),ensure_ascii=False,indent=2))
