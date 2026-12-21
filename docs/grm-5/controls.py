from rates import *
from independent import convert,solve
from mentor import pathcheck,program
def run():
 rows=loadtest('primary');y=labels(rows)
 contrast=[];checks=[];summary=[];patterns=[]
 for a in ARMS[:4]:
  base=pred(a,'main/b64');m=ok(base,y)
  for f in CONTROLS:
   fz=pred(a,'ablate/'+f)
   same=(fz['status']==base['status'])&(fz['answer']==base['answer'])
   good=ok(fz,y)
   for i,cat in enumerate(CAT):
    mask=(np.arange(len(y))//4%4==i)
    change=mask&(np.arange(len(y))%4<2)
    stable=mask&~change
    contrast.append(dict(arm=a,mode=f,category=cat,n=mask.sum()*7,change_difference=(~same[:,change]).mean(),stable_difference=(~same[:,stable]).mean(),fix=(good[:,mask]&~m[:,mask]).sum(),loss=(~good[:,mask]&m[:,mask]).sum(),accuracy=good[:,mask].mean()))
  conflict=pred(a,'ablate/conflict')
  new=[]
  for q,w,_ in rows:
   v=[c[:]for c in w]
   for c in v:c[1]=1 if c[1]!=1 else 4;c[7]=0 if c[7]else 2
   new.append(number(convert(solve(q,v))))
  new=np.asarray(new);diff=y!=new
  checks.append(dict(arm=a,total=7*len(y),changed=diff.sum()*7,same_input=(a[-1]=='H'),accuracy=ok(conflict,new).mean(),new_on_changed=ok(conflict,new)[:,diff].mean(),old_on_changed=ok(conflict,y)[:,diff].mean()))
  pcode=base['ops']
  for i in range(8):
   sub=np.arange(len(y))//4%8==i
   codes=Counter(tuple(int(z)for z in r if z>=0)for r in pcode[:,sub].reshape(-1,pcode.shape[2]))
   seq,cnt=codes.most_common(1)[0]
   patterns.append(dict(arm=a,category=CAT[i%4],family='max'if i<4 else 'min',distinct=len(codes),mode_share=cnt/(sub.sum()*7),mode=' '.join(OPS[k]for k in seq)))
  for k in [0,2,4,8,16,32,64]:
   z=pred(a,'main/b'+str(k));p=z['ops'];w=z['cost'];success=ok(z,y)
   for name,mask in [('all',np.ones(8192,bool)),('change',np.arange(8192)%4<2),('stable',np.arange(8192)%4>=2)]:
    count=len(rows)*7
    bits=np.unpackbits(z['used'],axis=-1).reshape(7,8192,5,8)
    size=np.array([len(x[1])for x in rows])
    full=(bits.sum(-1)==size[None,:,None]).all(2)
    numberonly=(bits.sum((2,3))>0)&(bits[:,:,1:3].sum((2,3))==0)
    summary.append(dict(arm=a,budget=k,part=name,n=int(mask.sum()*7),all_fields=full[:,mask].mean(),only_numbers=numberonly[:,mask].mean(),act=(bits[:,:,1].sum(-1)>0)[:,mask].mean(),respond=(bits[:,:,2].sum(-1)>0)[:,mask].mean(),solved_both=((bits[:,:,1].sum(-1)>0)&(bits[:,:,2].sum(-1)>0)&success)[:,mask].mean(),repeated=((w[:,:,0]-w[:,:,7])>0)[:,mask].mean(),no_call=(w[:,:,0]==0)[:,mask].mean(),route_change=((p[:,0::2]!=p[:,1::2]).any(-1))[:,mask[::2]].mean()))
 tab('interventions',contrast);tab('mismatch',checks);tab('traffic',summary);tab('programs',patterns)
 # Offline full-information readout. All returned columns made available to the scoring program, not the policy.
 first=rows[:64];data=Batch(first);proof=[]
 for ix,((q,w,y),res)in enumerate(zip(first,data.hidden)):
  f,h,t,c,l=res[:,:len(w)]
  values={6:t*l,8:f*h+t*l,18:h*t*l}[q[0]]
  out=float(values.max()if q[1]==1 else values.min());assert out==y
  proof.append(dict(item=ix,all_columns=res[:,:len(w)].tolist(),answer=out))
 put(OUT/'full-info.gz',proof)
 put('full-info.json',dict(rows=len(proof),verified=len(proof),policy=False,ref=fh(OUT/'full-info.gz')))
 # Validate both optimal responses and ambiguous order examples
 old=loadtest('retro4');ordered=[(q,w,y)for q,w,y in old if q[0]==12]
 weak=0
 for q,w,y in ordered:
  perf=[]
  for subset in range(1<<len(w)):
   active=[tuple(row)for j,row in enumerate(w)if subset>>j&1]
   if sum(x[3]for x in active)>q[5]:continue
   power=damage=0
   for f,k,d,c,l,en,fo,g,ex in active:
    damage+=(k if k!=6 else d)*(f+power)
    power+=l*int(g==fo and en)
   perf.append(damage)
  weak+=max(perf)<y
 put('order-check.json',dict(ordered=len(ordered),fixed_order_strictly_worse=weak))
if __name__=='__main__':
 with job('diagnostics'):run()
