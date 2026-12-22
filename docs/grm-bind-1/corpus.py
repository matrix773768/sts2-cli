"""Training-only issuer. No test files are read by this process."""
from execute import *
def run():
 plan=codecheck('plan');p=engine();t=teacher(p);at=time.perf_counter();audit=[];sources={}
 for l,n in enumerate(TRAIN):
  key='teach'+str(l);source=D/'learn'/f'{key}.gz'
  rows=dataset('train'+str(l));assert n==len(rows)
  tic=time.perf_counter()
  examples=[(q,t.program(q,i%2))for i,(q,w,y)in enumerate(rows)]
  assert len(set(sha(raw(sorted(w)))for q,w,y in rows))==n
  result=symbolic(p,bare(rows),[c for q,c in examples],64)
  valid=correct(p,result,rows)
  if not valid.all():
   put(D/'prep'/f'bad-lesson{l}.gz',[(int(i),int(result['status'][i]))for i in np.flatnonzero(~valid)])
   raise ValueError('invalid demonstrations')
  sources[key]=put(source,examples)
  a=dict(level=l,roots=n,signatures=len({B.signature(q)for q,c in examples}),raw_programs=len({tuple(c)for q,c in examples}),canonical=len({B.canon(c)for q,c in examples}),labels=sum(len(c)for q,c in examples),failures=int((~valid).sum()),VM_steps=result['cost'][:,4].sum(),reads=result['cost'][:,0].sum(),seconds=time.perf_counter()-tic)
  audit.append(a)
  progress('teach',sum(TRAIN[:l+1]),sum(TRAIN),time.perf_counter()-at,'corpus.py')
 put('teaching.json',dict(plan=fh('plan.json'),issuer=fh('corpus.py'),files=sources,rows=table('lesson',audit)))
if __name__=='__main__':
 with job('issue-demonstrations'):run()
