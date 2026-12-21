"""Conservative symbolic audit of logged operations only. Equivalent programs outside the small grammar are unclassified."""
from rates import *
def normalize(seq):
 stack=[]
 for i in seq:
  if i<0:break
  k=OPS[i]
  if k in ('amount','act','respond','level','cost'):stack.append(k)
  elif k in ('+','*')and len(stack)>=2:
   x,y=stack.pop(),stack.pop();stack.append('('+k+' '+' '.join(sorted([x,y]))+')')
  elif k in ('min','max','sum')and stack:stack.append(k+' '+stack.pop())
  elif k=='return'and len(stack)==1:return stack.pop()
  else:return ''
 return ''
def pathproof():
 rows=loadtest('primary');y=labels(rows);slots=read(T/'keys.gz')
 table=[];errs=[];pattern=[];dbg=[]
 for a in ARMS[:4]:
  z=pred(a,'main/b64');hit=paired(z,y);good=ok(z,y);got=critical(z,slots)
  zq=z['ops'];checked={}
  ids=np.arange(2048)
  for k in range(8):
   sel=ids%8==k;cat=k%4
   target=('max 'if k<4 else 'min ')+['(+ (* act amount) (* level respond))','(* (* level respond) act)','(* level respond)','(+ (* act amount) (* level respond))'][cat]
   q=zq.reshape(7,2048,4,-1)[:,sel];ct=Counter();p=np.zeros(q.shape[:-1],bool)
   for si in range(7):
    for j in range(256):
     for l,path in enumerate(q[si,j]):
      key=path.tobytes()
      if key not in checked:checked[key]=normalize(path)
      expr=checked[key]
      ct[expr or 'other']+=1;p[si,j,l]=expr==target
   assert np.all(~p.all(2)|hit[:,sel,2])
   critical_pair=got[:,sel,:2].all(2);passed=hit[:,sel,2]
   status=z['status'].reshape(7,2048,4)[:,sel]
   submitted=~(status!=0).any(2)
   table.append(dict(arm=a,category=CAT[cat],reduction='min'if k>=4 else 'max',n=passed.size,all4=passed.sum(),symbolic=p.all(2).sum(),fetched=critical_pair.sum(),failed_without_fetch=(~passed&~critical_pair).sum(),after_fetch_no_submission=(~passed&critical_pair&~submitted).sum(),after_fetch_wrong=(~passed&critical_pair&submitted).sum(),target=target))
   for expr,count in ct.most_common(5):pattern.append(dict(arm=a,cell=k,form=expr,n=count))
  for k in range(11):
   errs.append(dict(arm=a,error=k,n=int((z['status']==k).sum())))
  for b in [2,4,8,16,32,64]:
   p=pred(a,f'main/b{b}');prior=pred(a,'main/b'+str(BUD[BUD.index(b)-1]))
   nowok=ok(p,y);old=ok(prior,y)
   dbg.append(dict(arm=a,budget=b,fixed=int((nowok&~old).sum()),broken=int((old&~nowok).sum()),first_changed=int((p['ops'][:,:,0]!=prior['ops'][:,:,0]).sum())))
 tab('symbolic',table);tab('op_profiles',pattern);tab('failure_codes',errs);tab('budget_flow',dbg)
 print('proof',len(table),len(pattern))
if __name__=='__main__':
 with job('path-audit'):pathproof()
