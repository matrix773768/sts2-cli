"""Translate a zero-cost shared reference into the recorded physical proof for the second raw read.
Reused paths report zero *incremental* CPU. Recheck original accounting without charging twice."""
import audit2,rolling2
from base2 import *
inspect=audit2.inspect_path
def physical(r):
 if r[1]=='R'and r[2].endswith('-L.gz'):
  assert list(r[5:])==[0.,0,0]
  x=read(U/r[2]);assert x['seed']==r[0] and x['arm']=='L'and not x['model']and not x['forced']
  return inspect([r[0],'L',*r[2:5],0.,x['cpu'],x['od_ns']])
 return inspect(r)
if __name__=='__main__':
 audit2.inspect_path=physical
 with job():
  assert sys.argv[1]in ('stream','score')
  (rolling2.stream if sys.argv[1]=='stream'else rolling2.score)(sys.argv[2])
