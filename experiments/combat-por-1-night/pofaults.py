"""Read-only public fault excerpts. Keeps the original and diagnostic receipts distinct."""
from pobase import *
def short(a):return [[c['kind'],c['cost']]for c in a]
def main():
 raw=read(X/'incidents.json')
 assert len(raw)==7 and raw==read(Q/'incidents/done.json')
 rows=[]
 for v in raw:
  p=Q/'runs'/v['tag'];s=v['seed']
  a=read(resolve(v['new'],Q/'incidents'))
  z=next(y for y in read(p/'data.gz')if y['seed']==s and y['arm']==v['arm'])
  row=z if v['idx']is None else z['duels'][v['idx']]
  assert not row['ok']and a['seed']==s and v['steps']==a['step'] and a['room']==v['enc']
  if v['old']:
   old=read(resolve(v['old'],p))
   for k in ['actual','before','step','entry','wanted','reached','tape','ended']:assert old[k]==a[k]
  else:assert v['expected_terminal'] and not a['ended']
  before=a['before'];w=a['wanted'];r=a['reached']
  item=dict(seed=s,tag=v['tag'],arm=v['arm'],id=v['idx'],originalDump=bool(v['old']),trace=v['new']['hash'],
     room=v['enc'],step=v['steps'],diff=v['diff'],turn=before['round'],intendedTerminal=bool(w.get('terminal')),
     actuallyEnded=a['ended'],beforeHand=short(before['hand']),beforeTop=short(before['top']),relics=before['relics'])
  if 'hand'in v['diff']:
   assert any(k=='JossPaper'for k,c in before['relics']) and any(c['kind']=='Dazed'for c in before['hand'])
   assert r['hand'][0]['kind']=='Dazed' and r['top'][0]['kind']==w['hand'][0]['kind']
   for ref,name in ((r,'actual'),(w,'forecast')):
    item[name]=dict(hand=short(ref['hand']),top=short(ref['top']),hp=ref['hp'])
  if 'exhaust'in v['diff']:
   right=r['exhaust'];left=w['exhaust'];idx=[i for i,(a,b)in enumerate(zip(right,left,strict=True))if a!=b]
   assert idx==[3,4] and sorted(map(sig,right))==sorted(map(sig,left))
   assert v['latest'][-2]['card']=='FlakCannon'
   item.update(changed=idx,actual=short(right),forecast=short(left))
  rows.append(item)
 assert sum(r['originalDump']for r in rows)==5
 if ARC:assert read(X/'fault-check.json')==rows
 else:put(X/'fault-check.json',rows)
 print(len(rows),'native failures retained and matched',now())
if __name__=='__main__':main()
