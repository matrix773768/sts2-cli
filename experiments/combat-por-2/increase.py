"""Expand only training, before seeing any five-arm dev or holdout result."""
from pobase import *
def main():
 with writer():
  verify()
  assert not (Q/'locked.json').exists()and not(Q/'plans/DV.json').exists()
  assert (Q/'runs/DD/done.json').is_file()
  assert all(read(p)['role']in ('train','dev')for p in (Q/'plans').glob('*.json'))
  d=read(X/'dose.json')
  assert d['tier']=='M'and d['trainRoots']==16384
  for f in ('series.py','residual.py','prelock.py','schedule.py'):
   put(Q/'M-initial'/f,(HERE/f).read_bytes())
  assert fh(X/'price.json')==fh(Q/'fit/main/price.json')
  assert fh(HERE/'series.py')==read(Q/'plans/DD.json')['code']
  tags=['T0','T1','T2']
  x=read(Q/'fit/main/verified.json')
  assert sum(t['roots']for t in x)==16961
  d.update(revision='Additional training alone, per user direction. Hold fixed M development, combat and natural sizes. Only the largest trained version eligible for nomination.',
    priorDose=fh(Q/'dose.json'),priorPrice=fh(X/'price.json'),initialVerification=fh(Q/'fit/main/verified.json'),
    trainRoots=131072,trainCap=None,initialVerified=16961,nextId=327,priorTags=tags,
    training='Chronological extension of 327 worlds by 2112 then 64 at a time to 131072 valid roots. No overlap. Keep initial T1 unissued suffix permanently unissued under T1.',
    freeze=now(),prefixSupply='Initial 28 independently validated blocks used unchanged. Prefix check on 16384 index and numerical matrix before refit.')
  h=put(X/'increase.json',d);assert h==put(Q/'increase.json',d)
  event('training only increased',digest=h)
  print(now(),h)
if __name__=='__main__':main()
