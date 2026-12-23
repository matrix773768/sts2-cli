"""Package the two public menus and the two disjoint condition panels, with outcomes aligned by key."""
from base2 import *
def dec(z,i):
 return dict(end=z['end'],won=int(z['win']),index=i)
def collect():
 output=[];allkeys=set()
 for j in (42,43):
  t=readtab('case-worlds')[j];s=readtab('stack-case')[j-42]
  assert t['seed']==s['seed']and t['seq']==s['pair']=='928'
  panels={};pre=None
  for name,row,ix in [('retest',t,j),('stack',s,j+390)]:
   path=U/f'tasks/{name}/{ix:05d}.gz';receipt=U/f'proof/{name}/{ix:05d}.gz'
   plan=read(path);p=read(receipt);raw_data=unbind(p['ref'])
   assert p['plan']==fh(path)==raw_data['plan']and p['ref']['hash']==row['proof']
   panel=plan['summary'];raw_root=panel['source']
   assert str(raw_root['seed'])==t['seed']and raw_root['hash']==t['source']
   if not pre:pre=panel['view']['pre']
   else:assert pre==panel['view']['pre']
   assert pre['boss']==t['boss']and pre['hp']==int(t['hp'])and raw_root['menu'][raw_root['pick']]==t['choice']
   group,=plan['groups'];targets=group['targets'];assert len(targets)==128
   labels=[v['name']for v in group['styles']];labels0=set(labels)
   keys=[];ends=defaultdict(dict)
   for target in targets:
    assert target['hp']=='actual'and target['enc']==t['boss']
    ident,randomkey=target['key'];assert ident not in allkeys;allkeys.add(ident)
    keys.append([ident,str(randomkey)])
   for pos,(x,y)in enumerate(zip(raw_data['rows'],p['receipts'],strict=True)):
    assert x['req']==y[0] and x['boundary']==y[1] and y[2][:2]==[x['win'],x['end']]
    a,=x['n'];k=x['k'];assert a in labels0 and k not in ends[a]and k<128
    ends[a][k]=dec(x,pos)
   win={a:''.join(str(ends[a][i]['won'])for i in range(128))for a in labels}
   if name=='retest':
    assert ''.join('d-+w'[int(l)*2+int(r)]for l,r in zip(win['t'],win['a']))==t['raw_signs']
   else:
    assert win=={x['action']:x['signs']for x in readtab('stack-actions')if x['seed']==s['seed']}
   panels[name]=dict(tasks=bind(path),receipt=bind(receipt),fights=p['ref'],keys=keys,
    win=win,final_hp={a:[ends[a][k]['end']for k in range(128)]for a in labels},
    position={a:[ends[a][k]['index']for k in range(128)]for a in labels})
  output.append(dict(seed=t['seed'],step=int(t['menu_step']),public=pre,menu=raw_root['menu'],
    formal=t['choice'],U=s['U'],scores={i:float(s['score'+i])for i in '0tu'},panels=panels))
 assert len(allkeys)==512
 put(X/'case928.json',output);print(fh(X/'case928.json'))
if __name__=='__main__':
 with job():collect()
