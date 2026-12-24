"""Existing third-act entry ledger only. No world or branch rollout in this step."""
from pobase import *
def run():
 counts=Counter();matches=[];seen=set()
 for k in [2,3,4]:
  p=L/f'outer-replay-{k}/main/study'
  for f in sorted(p.glob('*/*/*/*.receipt.json')):
   a=read(f)
   for j,t in enumerate(a.get('battles',[])):
    enc=t[2]
    if enc not in ('QUEEN_BOSS','KNIGHTS_ELITE'):continue
    counts[(k,enc)]+=1
    file=a.get('file')
    if not file or 'path'not in file:continue
    src=A/file['path']
    if not src.is_file():continue
    out=(a['seed'],enc)
    if out in seen:continue
    if fh(src)!=file['sha256']:continue
    e=read(src)
    if not e['verified']or e['seed']!=a['seed']:continue
    world=e['world']
    if j>=len(world['settled'])or world['settled'][j]['enc']!=enc:continue
    u=world['settled'][j]
    assert u['entry_step']==world['ov_fights'][j]['step'] and world['ov_fights'][j]['entry']['act']==3
    assert all(world['tape'][h]==i for h,i,_ in u['actions'])
    matches.append(dict(seed=e['seed'],enc=enc,fight=j,step=u['entry_step'],path=file['path'],sha=file['sha256'],source=k,receipt=bind(f,A)))
    seen.add(out)
 print(now(),counts,len(matches),Counter(t['enc']for t in matches))
 put(X/'third-list.json',dict(examined={str(k):v for k,v in counts.items()},matches=matches))
if __name__=='__main__':run()
