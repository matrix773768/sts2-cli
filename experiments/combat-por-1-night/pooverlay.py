"""Reconstruct the locked source subset from the pinned original. No compiler or native execution."""
from pobase import *
import popatch
def archive():
 blobs={};refs={};builds={}
 for p in sorted((Q/'build').iterdir()):
  if p.name=='target':continue
  ref=refs[p.name]={}
  for f in sorted((p/'overlay').glob('*')):
   assert f.suffix in ('.rs','.py')
   s=f.read_text('utf8');assert sha(s.encode())==fh(f)
   ref[f.name]=fh(f);blobs[fh(f)]=s
  if not (p/'meta.json').exists():continue
  m=read(p/'meta.json')
  assert m['parent']==fh(V/'build.json')
  resolve(m['binary'],A);resolve(m['build'],Q)
  for k,h in m['spec'].items():assert fh(p/'source'/k)==h,(p,k)
  builds[p.name]=m
 t=dict(builds=builds,overlay=refs,text=blobs)
 if ARC:assert t==read(X/'overlays.gz')
 else:put(X/'overlays.gz',t)
 return t
def check_release(t):
 for name in ('p10','p11'):
  ref=t['overlay'][name]
  for fn,h in ref.items():
   p=(HERE/'p10/por.rs'if ARC else Q/'build/p10/overlay/por.rs')if name=='p10'and fn=='por.rs'else HERE/fn
   assert fh(p)==h
   assert sha(t['text'][h].encode())==h
  # Reapply pinned patch, with the sole P10 vs P11 source file difference.
  patch=popatch.overlay(src)
  if name=='p10':patch['src/bin/por.rs']=t['text'][ref['por.rs']].encode()
  wanted=read(V/'build.json')['code'].copy()
  for k,h in wanted.items():assert fh(src/k)==h
  wanted.update({k:sha(v)for k,v in patch.items()})
  assert wanted==t['builds'][name]['spec']
 assert t['builds']['p10']['binary']['hash']==read(X/'protocol.json')['producer']['sha256']
 print('P10/P11 overlay ok',len(t['builds']),len(t['text']))
if __name__=='__main__':check_release(archive())
