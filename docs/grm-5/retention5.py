"""Post-hoc paired description, using only the prespecified 32 groups in stored snapshots."""
from figures import chart
from base5 import *
def inspect():
 rows=read(T/'primary.gz')[:128];y=np.array([r[2]for r in rows])
 z=loadtab('primary-curve');table=[];forget=[];scores={};replay={}
 for a in ARMS[:4]:
  step=[(2,1024),(3,256),(3,512),(3,1024),(4,1024),(5,8192)]
  log=read(OUT/f'train/{a}/log.gz')
  for q in log:
   for k,f in enumerate(q['prev']):
    forget.append(dict(arm=a,level=q['level'],step=q['u'],old=k,accuracy=f,correct=round(f*2688),total=2688,review=q['review']))
  scores[a]=[];replay[a]=[]
  for l,u in step:
   name=f'curve/{l}_{u}_primary_64'
   path=OUT/f'test/{a}/{name}.npz'
   assert fh(path)==read(path.with_suffix('.meta'))['sha']
   w=np.load(path)
   valid=w['status']==0
   right=(valid&(w['answer']==y)).reshape(7,32,4).all(2)
   recorded=next(i for i in z if (i['arm'],i['level'],i['step'],i['K'])==(a,str(l),str(u),'64'))
   assert all(x.sum()==int(recorded[str(seed)])for x,seed in zip(right,IDS))
   if l==2:base=right
   old=next(i for i in log if i['level']==l and i['u']==u)
   acc=old['prev'][2]if l>2 else old['check']['rate']
   scores[a].append(right.mean());replay[a].append(acc)
   for i in [None]+list(range(8)):
    mask=np.arange(32)%8==i if i is not None else np.ones(32,bool)
    p=right[:,mask];b=base[:,mask]
    row=dict(arm=a,level=l,step=u,cell='all'if i==None else i,groups=p.size,correct=p.sum(),old_and_new=(p&b).sum(),lost=(b&~p).sum(),gained=(~b&p).sum(),declining_seeds=(b.sum(1)>p.sum(1)).sum(),unsubmitted=(~valid.reshape(7,32,4)[:,mask].all(2)).sum())
    table.append(row)
 tab('paired-retention',table);tab('old-checks',forget)
 ticks=['L2 末','L3 256','L3 512','L3 末','L4 末','L5 末']
 chart('retention','跨课程的组合迁移变化','上图固定 32 个主组，每组四答全对。下图为已学 L2 的常规单题，口径不同。横轴按快照等距，时间间隔不同。',[
 ('未联合训练的组合，K64，每点 32 组 × 7 种子',ticks,scores,1),
 ('常规 L2，入级末点 8,192 题，之后为旧级固定前 384 题',ticks,replay,1)])
if __name__=='__main__':
 with job('paired-retention'):inspect()
