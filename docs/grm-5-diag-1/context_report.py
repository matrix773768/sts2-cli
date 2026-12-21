"""Supplemental descriptive breakouts after reading the fixed comparisons. No new queries."""
from paths import *
def context():
 words=js(D/'ops.json');index={w:i for i,w in enumerate(words)};wn=np.array(words+['none'])
 perseed=[];patterns=[];traces=[];classes=[];matrix=[];chunk=[];failure=[]
 for a in ARMS:
  u,v=details(a,0),details(a,1)
  old=u['hit'];new=v['hit'];loss=old&~new
  for part,mask in [('all',np.ones_like(loss)),('lost',loss),('lost_groups',np.repeat(group(u)&~group(v),4,axis=1))]:
   for i,z in enumerate([u,v]):
    meta=dict(arm=a,stage=STAGES[i],scope=part)
    for c in np.unique(z['fault']):
     sel=mask&(z['fault']==c)
     classes.append(dict(**meta,outcome=c,rows=sel.sum(),miss_key=(sel&~z['key']).sum(),miss_fields=(sel&~z['required']).sum(),read_no_col=(sel&z['required']&(z['first']<0)).sum(),col_no_red=(sel&(z['first']>=0)&(z['red']<0)).sum(),red=(sel&(z['red']>=0)).sum()))
    for reduce in ['all','max','min']:
     sel=mask if reduce=='all'else mask&((np.arange(8192)//16%2)==RED.index(reduce))
     col=sel&(z['first']>=0);k=wn[z['nextop']]
     for groupname,b in [('all',sel),('column',col)]:
      t=z['divergence'];p=z['proof_at'];diff=t>=0;has=p>=0
      traces.append(dict(**meta,target=reduce,rows=b.sum(),set=groupname,read_all=(b&z['required']).sum(),numeric_column=(b&(z['numeric']>=0)).sum(),symbolic=(b&(z['first']>=0)).sum(),diverged=(b&diff).sum(),diff_step1=(b&(t==0)).sum(),certified=(b&has).sum(),later=(b&has&diff&(p>t)).sum(),same=(b&has&diff&(p==t)).sum(),max=(b&(k=='max')).sum(),min=(b&(k=='min')).sum(),sum=(b&(k=='sum')).sum(),sumSubset=(b&(k=='sumSubset')).sum(),neural=(b&(k=='neural')).sum(),read=(b&np.isin(k,words[:10])).sum(),other=(b&~np.isin(k,words[:10]+['max','min','sum','sumSubset','neural','none'])).sum(),confirmed=(b&(z['red']>=0)).sum(),correct=(b&z['hit']).sum()))
  for i in (0,1):
   stage=STAGES[i]
   for mode in ('grid','pre','rev','submit'):
    z=arr(a,i,mode);s=z['ops'].reshape(7,512,5,3,2,128)
    hit=z['hit'].reshape(7,512,5,3,2);valid=z['status'].reshape(hit.shape)==0
    for j,g in enumerate(GS):
     n=0 if mode=='grid'else len(prefix(g,mode=='rev'))+int(mode=='submit')
     for t in range(2):
      for r,target in enumerate(RED):
       meta=dict(arm=a,stage=stage,mode=mode,goal=g,threshold=t,target=target)
       p=s[:,:,j,r,t];h=hit[:,:,j,r,t];ok=valid[:,:,j,r,t];free=wn[p[:,:,n]]
       def count(m):return int(m.sum())
       got=free==target
       wait=wn[p[:,:,n+1]]
       matrix.append(dict(**meta,n=h.size,valid=count(ok),hits=count(h),immediate=count(got),immediate_wrong=count(got&~h),other_correct=count(~got&h),direct_return=count(free=='return'),immediate_then_return=count(got&(wait=='return')),remaining=count(~h),continue_error=count((free!='return')&~h),**{b:count(free==b)for b in ('max','min','sum','sumSubset','neural','ceil','clamp0','where','<=energy','dup')}))
       if mode not in ('pre','submit')or t==1:continue
       # Diagnostic motifs chosen after looking at examples; count ordered tokens, including their exact offsets.
       for seq in (['max','act','amount','*','max','-','return'],['max','amount','act','*','max','-','return'],['ceil','amount','-','clamp0'],['<=energy'],['dup'],['cost']):
        off=n-int(mode=='submit'and seq[0]=='max')
        take=(p[:,:,off:off+len(seq)]==[index[w]for w in seq]).all(-1)
        if take.any():
         for sd,seed in enumerate(SEEDS):
          perseed.append(dict(**meta,seed=seed,offset=off,fragment=' '.join(seq),matches=count(take[sd]),wrong=count(take[sd]&~h[sd])))
        if take.any():chunk.append(dict(**meta,offset=off,fragment=' '.join(seq),matches=count(take),wrong=count(take&~h)))
       wrong=Counter(tuple(x[x>=0])for x in p[~h])
       for z0,k in wrong.most_common(3):patterns.append(dict(**meta,total_errors=int((~h).sum()),n=k,length=len(z0),head=' '.join(words[w]for w in z0[:24]),truncated=len(z0)>24))
 for k,v in [('motif-by-seed',perseed),('diagnosis',classes),('first-proof',traces),('confusion',matrix),('observed-fragments',chunk),('frequent-errors',patterns)]:table(k,v)
if __name__=='__main__':
 check()
 with job('supplement'):context()
