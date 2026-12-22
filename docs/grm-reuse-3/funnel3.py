"""Paired transitions, descriptive strata only. No counterfactual credit assignment."""
from base import *
def main():
 codecheck('submission')
 items=[load(path('trace/main',c))for c in names('main')]
 data={k:np.concatenate([s[k]for s in items])for k in items[0]if k!='labels'}
 n=len(data['layer']);s=codecheck('plan')['ns']
 a=lambda k:data[k].reshape(n,s,4)
 q=np.repeat((data['audit'][:,0]>0)[:,None],s,1)
 result=[]
 for layer in ('MV','M','V','I','U'):
  sel=np.repeat(np.isin(data['layer'],[LAYERS.index(i)for i in layer])[:,None],s,1)
  for x,y in [(3,0),(3,1),(3,2),(1,0),(2,0)]:
   def stage(k):return a(k)[:,:,x]+2*a(k)[:,:,y]
   changes=stage('valid')
   for what in ('source_match','admitted','touched','any_found'):
    if what=='source_match'and layer in ('I','U'):continue
    v=stage(what)
    for j,name in enumerate(['neither','gained','lost','both']):
     chosen=sel&(v==j)
     if what=='any_found':chosen&=q
     z=changes[chosen]
     gain=int(sum(z==1));loss=int(sum(z==2))
     result.append(dict(layer=layer,contrast=ARMS[x]+'-'+ARMS[y],stage=what,condition=name,n=len(z),gain=gain,loss=loss,net=gain-loss,
        left=(z%2).sum(),right=(z//2).sum(),identical=(z==3).sum()))
    assert sum(row['n']for row in result[-4:])==int((sel&q if what=='any_found'else sel).sum())
 table('transitions',result)
 print(len(result))
if __name__=='__main__':
 with job('paired-transitions'):main()
