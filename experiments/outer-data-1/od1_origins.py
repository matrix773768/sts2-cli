"""Count existing assets by physical trajectory, retaining denominator and use restrictions."""
from foundation import *
import re
def collect():
 rows=[]
 def line(name,role,gate,total,listed,roots,size,basis,comment=''):
  rows.append(dict(source=name,original=role,reason=gate,assigned=total,paths=listed,unique=roots,bytes=size,basis=basis,remark=comment))
 v=read(V/'inventory.json.gz')['files']
 r=L/'outer-route-p2/main'
 assert fh(r/'inventory.json.gz')==read(r/'closed.json')['manifest']
 inv=read(r/'inventory.json.gz')
 extra=read(r/'confirm.json')['prefix']
 assert len({k[0]for k in read(r/'confirm.json')['rows']}|{extra})==1024
 line('ROUTE-P2','独立确认','验收保留',1024,len(read(r/'confirm.json')['rows'])+1,1024,sum(n for k,(n,h)in inv.items()if k.startswith('confirm/')or k in ['prefix.gz','extended/result.gz']),'封存清单与确认行','1 个前缀另列')
 roster=read(V/'reservation.json')['roles']
 def trajectory(index,prefix):
  x={k:n for k,(n,h)in index.items()if k.startswith(prefix+'/')and re.fullmatch(r'[0-9]+-[a-zA-Z0-9]+\.gz',Path(k).name)}
  return len(x),len({int(Path(k).name.split('-')[0])for k in x}),sum(x.values())
 old=read(U/'historical.json')
 represented=set()
 for role in ['development','legacy','rejected']:
  group=load(old['roles'][role]);keys={x['ref'][2]for x in group}
  assert not represented.intersection(keys);represented.update(keys)
  for x in group:assert v[x['ref'][2]]==[x['ref'][4],x['ref'][3]]
  line('BV8/L/'+role,'正式训练',dict(development='后续开发',legacy='逐局核验',rejected='后续选择或诊断冲突')[role],len(group),len(keys),len(keys),sum(v[k][0]for k in keys),'连续 184 批中原序位置','纳入数见分批结果')
 extra={k:n for k,(n,h)in v.items()if k.startswith('training/')and k.endswith('-L.gz')and k not in represented}
 line('BV8/L/extra','越过学习窗','不属原封存训练批',len(roster['training'])-len(represented),len(extra),len(extra),sum(extra.values()),'预留剩余与原盘清单','含未使用尾段')
 for phase in ['confirm','dev','diagnostic','panel','regret','takeover','probe','branch-training','branch-diagnostic','parity','reverse']:
  count,uniq,size=trajectory(v,phase)
  if count:line('BV8/'+phase,phase,'验收、开发、分支或工程',uniq,count,uniq,size,'已发生独立根','四臂同根只记一次')
 line('BV8/singles','条件战斗','非自然完整局','',sum(k.startswith('singles/')for k in v),'',sum(n for k,(n,h)in v.items()if k.startswith('singles/')),'文件')
 for i in range(15):
  d=B/f'G{i:04d}';z=read(d/'reserve.gz')['worlds']
  if i<14:
   assert fh(d/'inventory.gz')==read(d/'seal.json')['artifacts']['inventory.gz']['sha']
   b=read(d/'inventory.gz')['files']
  else:b={p.relative_to(B).as_posix():[p.stat().st_size,None]for p in (d/'training').glob('*/*-*.gz')if p.parent.name.isdigit()}
  if not i:
   for grp in z:
    paths=[(k,n)for k,(n,h)in b.items()if '/'+grp+'/'in k and re.fullmatch(r'[0-9]+-[a-zA-Z0-9]+\.gz',Path(k).name)]
    line('BV9/G0/'+grp,grp,'工程、面板或独立保留',len(z[grp]),len(paths),len(set(int(Path(k).name.split('-')[0])for k,n in paths)),sum(n for k,n in paths),'预留与封存清单')
   continue
  x={k:n for k,(n,h)in b.items()if '/training/'in k and k.split('/')[2].isdigit()and '-'in Path(k).name and k.endswith('.gz')}
  assert x and all(p.endswith('-P.gz')for p in x)
  roots={int(Path(k).name.split('-')[0])for k in x}
  assert roots<={v['seed']for v in z['training']}
  line(f'BV9/G{i:02}/P','训练','P 选牌非正式整批排除',len(z['training']),len(x),len(roots),sum(x.values()),'预留与封存清单' if i<14 else '预留与停靠目录','不含复演、条件战斗')
 for root in [P,G]:
  inv={k:[n,h]for k,n,h in load(read(root/'closed.json')['inventory'],root)}
  for phase in (['natural','menuIn','branch','practice','parity']if root==P else ['race/'+k for k in ('confirm','opportunities','replicate','stable','wide','credit','card','constant','skip2','exchange','dose','rerun','rehearsal')]+['parity']):
   count,uniq,size=trajectory(inv,phase)
   if not count:continue
   if phase=='race/confirm':tot=11264;use='共同确认，含只引用同策及未决'
   elif phase=='natural':tot=256;use='四臂独立确认'
   elif phase in ('race/opportunities','race/replicate'):tot={'race/opportunities':6144,'race/replicate':5120}[phase];use='发现与复验，不因 L 同策而转训'
   else:tot=uniq;use='选择性分支、重复引用、工程或开发'
   line(root.parent.name+'/'+phase,phase,use,tot,count,uniq,size,'已存轨迹，不累计同根臂')
 for d in [D,L/'grm-bind-1/run01',L/'grm-reuse-1/run01',L/'grm-reuse-2/run01',L/'grm-reuse-3/run01',L/'grm-research-1/run01']:
  p=d/'closed.json'
  if not p.exists():continue
  z=read(p)
  line(d.parent.name,'静态、拟合、单战或诊断','缺完整正式自然训练来源',None,z.get('files',z.get('count')),None,z.get('bytes'),'原封存总量，非局数')
 print(len(rows),'source groups',now())
 return rows
if __name__=='__main__':
 rows=collect()
 print([(r['source'],r['paths'],r['unique'])for r in rows if 'G0/'in r['source']or 'confirm'in r['source']])
