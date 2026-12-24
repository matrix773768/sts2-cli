"""User-requested reduction before any confirmation. Retain the old plan and the sealed prefix."""
from pobase import *
def main():
 with writer():
  verify()
  assert paused()and read(Q/'control.json')['reason']=='manual'
  assert not (Q/'locked.json').exists()and all(read(p)['role']in ('dev','train')for p in (Q/'plans').glob('*.json'))
  files=sorted((Q/'runs/T1/rows').glob('*.gz'),key=lambda f:int(f.stem))
  rows=[read(p)[0]for p in files]
  old=read(Q/'tier.json')
  decision=next(r for r in old['choices']if r['tier']=='M')
  assert len(rows)==191 and [r['i']for r in rows]==list(range(96,287))
  assert len(list((Q/'runs/T1/raw').glob('*.gz')))==len(rows)
  assert all(r['ok']and not r['check']['combat']for r in rows)
  for r in rows:resolve(r['artifact'],Q/'runs/T1')
  assert all(orjson.loads(f.read_bytes().splitlines()[-1])['active']==0 for f in(Q/'meter').glob('*.jsonl'))
  roots=read(Q/'runs/T0/done.json')['teach']+sum(r['items'][0]['teach']for r in rows)
  assert roots==14959
  d=dict(old,**decision)
  d.update(original=fh(Q/'tier.json'),request='User selected M after observing pilot time, before holdout or adaptive comparison.',revised=now(),
    pause=read(Q/'control.json'),checkpoint=read(Q/'progress.json'),digest=sig(rows),shards=len(rows),roots=roots,
    training='chronological T0 plus closed prefix of T1 then T2 40 worlds, additional 16 only if short. First 16384 valid roots.',
    confirm='first 384 donors, 1024 natural starts; common entrance 32 donors, old bridges 64 donors and 128 worlds. Dev indices 32..159. No edits to original roster or original L+ tier.')
  h=put(X/'dose.json',d);assert h==put(Q/'dose.json',d)
  event('user reduction M',sha256=h)
  put(Q/'control.json',dict(at=now(),previous=d['pause'],action='resume',reason='M after user choice'),replace=True)
  print(now(),h)
if __name__=='__main__':main()
