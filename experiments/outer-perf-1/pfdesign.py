"""Permanently segregated experimental sequence. No generic seed/production entry point."""
from pfbase import *
from pfrun import lock_arm,code
from pfcheck import pairs
def audited(tag):
 doc=read(Q/'audits'/(tag+'.gz'))
 assert doc['summary']['tag']==tag and doc['source']in (fh(HERE/'pfcheck.py'),fh(HERE/'pfcheck_v1.py'))
 return doc
def compare(a,b):
 d,f=audited(a),audited(b)
 return dict(left=a,right=b,ratio=pairs(d,f),semantics=f['summary']['semantics'],inputs=[fh(Q/f'audits/{tag}.gz')for tag in (a,b)])
def plan(seq,stage,why,tests):
 assert all(not run_path(v[0]).exists()for v in seq)
 assert all(set(c.keys())==set(cfg().keys()) for t,p,c in seq)
 out=dict(step=stage,at=now(),ids=fh(X/'roster.gz'),code=code(),sequence=seq,reason=why,comparisons=tests,
    exclusion='no post-outcome or runtime exclusions. freeze on discrepancy or new faults; dock and drain on guard',guard='AC, RAM >=3.9GB, disk >110GB, 100GB after reserve, decimal')
 put(Q/'design'/(stage+'.json'),out)
 for tag,panel,c in seq:
  lock_arm(tag,panel,c,design=fh(Q/'design'/(stage+'.json')))
 print(stage,now(),[(t,p)for t,p,c in seq])
def screening():
 c=[compare(a,b)for a,b in [('U','P'),('P','H'),('H','Hq')]]
 print([d['ratio']for d in c])
 assert c[0]['ratio']>1
 plan([('repeat','screen',cfg(P=6)),('windowA','window',cfg(P=8,q=3)),('windowB','window',cfg(P=8,q=3,buffer=2))],
   'window','A same-P repeat for short-window noise. Compare one vs two outstanding blocks at best single-block screening allocation. No live continuation.',c)
def freeze(b,c):
 options={'P':cfg(P=6),'Hq':cfg(P=8,q=3),'Pbuf':cfg(P=6,buffer=2),'Hbuf':cfg(P=8,q=3,buffer=2)}
 comp=[compare('P','repeat'),compare('windowA','windowB'),compare('P','Hq')]
 assert b!=c
 order=['BC','CB','CB','BC']
 seq=[(f'{a}{i}',f'pair{i}',options[b if a=='B'else c])for i,k in enumerate(order,1)for a in k]
 plan(seq,'paired',dict(B=b,C=c,order=order,panels=4,n=256,block=128,metric='all eligible / continuous [first block issue, last ordered readback], cold and drain also reported',
   recommend='same semantics, no new incidents, faster in each order, overall advantage exceeds duplicate P deviation (fast/slow - 1). Otherwise retain P or report uncertain.',
   stable='recommended configuration, 2176 reserved, cycle=16. No selection on winners or timing within panel.'),comp)
if __name__=='__main__':
 with writer():
  verify()
  if sys.argv[1]=='window':screening()
  elif sys.argv[1]=='freeze':freeze(*sys.argv[2:])
  else:raise ValueError(sys.argv)
