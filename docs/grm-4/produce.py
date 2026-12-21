from truth import *
def name(k):return OUT/'formal'/f'{k:03d}'
def ingest():
 assert read('plan.json')['inputs']['truth.py']==fh('truth.py')
 receipt=[]
 for k,(g,c) in enumerate(groups()):
  pairs,cmd=panel(g,c)
  q=name(k)
  before=time.perf_counter()
  raw,y=labels(pairs,cmd)
  receipt.append(dict(id=k,family=g,actor=c,rows=len(cmd),public=put(q/'inputs.gz',[[s.packed()for s in pair]for pair in pairs]),native=put(q/'raw.gz',[cmd,raw]),truth=put(q/'truth.gz',y),sec=time.perf_counter()-before))
  if k%8==0:guard();print(now(),g,c)
 tab('labels',receipt)
if __name__=='__main__':
 with job('reference'):ingest()
