"""First judge. No pretraining, adaptation, or answer generation."""
from base import *
def access(tag,c):
 if tag=='main':
  locked=codecheck('submission')
  assert locked['main'][c]==fh(path('pred/main',c))
 d=codecheck('issued-'+tag)['world'][c]
 assert all(fh(path(k,c))==d[k]for k in ('public','private'))
 assert block(path('pred/'+tag,c))['public']==d['public']
 a=load(path('private',c));g=load(path('pred/'+tag,c))
 assert np.array_equal(a['id'],g['id'])
 return a,g
def score(tag,c):
 parent();import syntax as syn
 v,z=access(tag,c);slot=path('scores/'+tag,c)
 if block(slot):
  assert block(slot)['submission']==fh(path('pred/'+tag,c));return fh(slot)
 ranks=z['rank'];assert np.all((ranks>=0)&(ranks<=128))
 best=np.take_along_axis(z['ids'],(ranks-1).clip(0)[:,:,None],axis=2)[:,:,0]
 best[ranks==0]=-1
 rows=np.zeros_like(ranks)
 for i in range(len(v['id'])):
  gold=syn.vector(v['vx'][i],5,int(v['gold'][i]))
  assert np.array_equal(gold,v['vy'][i])
  for k in set(best[i].tolist())-{-1}:
   rows[i,best[i]==k]=(syn.vector(v['vx'][i],5,k)==gold).sum()
 result={k:v[k]for k in ('id','gold','origin','layer','sub','parent')}
 result.update(arms=z['arms'],table=np.stack([ranks,best,rows,(best==v['gold'][:,None]),(ranks<0)],2).astype('i4'))
 return save(slot,result,submission=fh(path('pred/'+tag,c)))['hash']
def score_all(tag):
 cases=names(tag)[1:]if tag=='pilot'else names(tag);t=time.monotonic();hashes={}
 for i,c in enumerate(cases):
  hashes[c]=score(tag,c)
  if i%4==0 or i+1==len(cases):progress('judge-'+tag,i+1,len(cases),t)
 put('judged-'+tag+'.json',dict(scores=hashes,at=now()))
if __name__=='__main__':
 with job('judge-'+sys.argv[1]):score_all(sys.argv[1])
