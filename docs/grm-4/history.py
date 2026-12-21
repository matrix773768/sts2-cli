from predict import *
OLD=[('S','Inflame','Conflagration'),('D','Prowess','Untouchable'),('F','FeelNoPainCard','TheHunt'),('A','CharonsAshes','Assassinate')]
def run():
 assert read('prediction-lock.json')
 code=read(P/'lists/entities.gz');z=read(P/'lists/combinations.gz')['Z']
 frozen=Frozen()
 ref=sum([read(A3/f'formal/Z/{j:04d}/events.gz')for j in range(5)],[])
 out=np.load(AD/'predictions/Z_E.npz');assert out['arms'].tolist()==['G','A16']and out['seeds'].tolist()==SEEDS
 assert np.array_equal(out['roots'],[v[0]for v in z])
 rows=[];forms=[]
 for g,source,c in OLD:
  xs=[];ds=[];ys=[];ids=[]
  for j,(uid,k,n,card,who,other,ctx,bg)in enumerate(z):
   if (k,n,card)!=(g,source,c):continue
   pair=[];y=[];ids.append(j)
   level=code[other]['rule'][-1];u=code[who]['form'];e,_,_,b,h,m,_,_=ctx
   ds.append((u,level))
   for on in (0,1):
    mods=[0]*6;mods['SDFA'.index(g)]=on*level
    s=rawscene(c,u,bg,e,b,h,m,mods,True)
    a,t=ref[j*2+on]
    assert a[2:6]==[b,e,h,m]and a[6:9]==mods[:3]and a[18]&1
    y.append(h-t[4]if g in 'SA'else t[2]-b)
    pair.append(s)
   xs.append(pair);ys.append(y)
  assert len(xs)==256
  frozen.prepare(itertools.chain.from_iterable(xs));val=[]
  for pair in xs:
   data=committee(pair,frozen.apis)
   assert all(o['status']=='ok'for p in data for o in p)
   val.append([[o['net'][int(g in 'DF')]for o in p]for p in data])
  pred=np.asarray(val).transpose(1,0,2);y=np.asarray(ys)[None,:,:]
  savearr(OUT/'history'/f'{g}.npz',pred=pred,y=y,ids=np.array(ids),forms=np.array(ds))
  for arm,a in [('E-G',out['sides'][0][:,ids]),('E-A16',out['sides'][1][:,ids]),('GRM4',pred)]:
   assert a.shape==(7,256,2)
   gate=(a[:,:,0]<8)&(a[:,:,1]>=8);pos=np.broadcast_to((y[:,:,0]<8)&(y[:,:,1]>=8),gate.shape)
   correct=(pred==y).all(-1);exact=np.isclose(a,y,rtol=0,atol=1.e-6).all(-1)
   flip=(pred[:,:,0]<8)&(pred[:,:,1]>=8)
   rec=dict(family=g,source=source,actor=c,arm=arm,roots=256,mae=float(abs(a-y).mean()),delta=float(abs(np.diff(a)-np.diff(y)).mean()),exact=int(exact.sum()),loss=int((exact&~correct).sum()),gain=int((~exact&correct).sum()))
   if g in 'DF':
    rec.update(positives=int(pos[0].sum()),TP=int((pos&gate).sum()),FP=int((~pos&gate).sum()),FN=int((pos&~gate).sum()),gate_gain=int(((flip==pos)&(gate!=pos)).sum()),gate_loss=int(((flip!=pos)&(gate==pos)).sum()))
    for u,r in sorted(set(ds)):
     keep=np.array([d==(u,r)for d in ds]);forms.append(dict(family=g,arm=arm,actor_up=u,level=r,roots=int(keep.sum()),pos=int(pos[0,keep].sum()),tp=int((gate&pos)[:,keep].sum()),fp=int((gate&~pos)[:,keep].sum()),fn=int((~gate&pos)[:,keep].sum())))
   rows.append(rec)
 tab('old',rows);tab('old-forms',forms);print(now(),len(rows))
if __name__=='__main__':
 with job('history'):run()
