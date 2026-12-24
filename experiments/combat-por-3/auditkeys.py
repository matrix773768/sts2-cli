"""Load canonical world identity with the engine's own module paths in a fresh interpreter."""
from pobase import *
import patch3,roster
def credentials():
 from od_ids import canon
 cfg=read(X/'protocol.json');registry=read(X/'roster.gz')
 assert fh(X/'protocol.json')==fh(Q/'protocol.json') and cfg['roster']==fh(Q/'roster.gz')==fh(X/'roster.gz')
 assert cfg['identity']==fh(X/'identity.json') and cfg['binary']==fh(Q/'build'/cfg['build']/'por.exe')
 prior=read(TD/'deep-exclude.gz')
 past={r[k]for r in prior['rows']for k in [0,2]};masters={int(r[1])for r in prior['rows']}
 ext=read(X/'deep-exclude.gz');assert ext['previous']==len(prior['rows'])
 gate=read(D/'live/occupancy.json');bits=resolve(gate['file'],T).read_bytes()
 assert fh(TD/'deep-exclude.gz')==registry['target']and gate['file']['hash']==registry['gate']
 for role,jobs in registry['worlds'].items():
  limit=cfg['n'if role=='root'else'm'];tag='D'+role
  assert [r['seed']for r in jobs[:limit]]==read(Q/'runs'/tag/'plan.json')['seeds']
  for r in jobs:
   assert canon(r['seed'])==r and int(r['master'])not in masters
   masters.add(int(r['master']))
   for v in [r['seed'],r['low32']]:
    assert v not in past and not roster.fence(bits,v)
    past.add(v)
 assert not list(E.glob('combat-deep*'))and not list(L.glob('combat-deep*'))
 meta=read(Q/'build'/cfg['build']/'meta.json');patch=patch3.overlay(src)
 assert all(meta['spec'][k]==sha(v)for k,v in patch.items())
 for k,h in meta['spec'].items():assert fh(Q/'build'/cfg['build']/'source'/k)==h
 for p in (Q/'runs').glob('*/build.json'):assert read(p)['binary']['sha256']==cfg['binary']
 return dict(fence=gate['file']['hash'],allocated=sum(map(len,registry['worlds'].values())),explicit=len(ext['rows']),scan=ext['scan'],
   prior=fh(TD/'deep-exclude.gz'),binary=cfg['binary'],files=len(meta['spec']),overlay=list(patch))

if __name__=='__main__':print('world-check',json.dumps(credentials()))
