"""Read-only cold confirmation of the sole check that finished on battery."""
from cold5 import run
from base5 import *
if __name__=='__main__':
 with job('cold-CH-AC'):
  assert guard()['power']==1
  f='tables/cold-CH.csv';before=fh(f)
  run('CH') # put() rejects any table differing by one byte
  assert fh(f)==before and guard()['power']==1
  put('powercheck.json',dict(arm='CH',cold_table=before,identical=True,at=now()))
