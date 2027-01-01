"""Cross-check primary observation queries by independent native playback."""
from reader121 import *
import time121 as td
import itertools
def timelines():
    out={};cost=Counter();source={};details={}
    with closing(Probe('pr4'))as pr:
        for p in sorted((V/'panel/dev').glob('*.gz')):
            a=read(p);v=read(V/'events/dev'/p.name);k=v['id']
            for alt in ('rows','extra'):
                for obs in a[alt]:
                    raw=obs.get('trace',v['full']);i=obs['i'];s=raw['trail'][i]
                    if not lookup(raw,i,4,'D'):continue
                    tape=v['tape']if alt=='rows'else v['tape'][:i]+[t['a']for t in raw['trail'][i:]]
                    line=td.datebook(raw,i);root=obs['key']
                    r=dict(id=k,full=raw,tape=tape)
                    for ia,ib in itertools.permutations(range(len(s['ids'])),2):
                        vals=[td.target(line,h,ia,ib)for h in (1,2,4)]
                        if any(y['status']!='observed'or y['first']is None for y in vals):continue
                        labels=[[dict(op='afterDown',phase='D',window=h,target=ia,other=ib),dict(value=y['amount'])]for h,y in zip((1,2,4),vals)]
                        sample=dict(obs,labels=labels,launches={str(h):y['amount']for h,y in zip((1,2,4),vals)})
                        row,=timeline_export(r,sample,alt,pr)
                        code=('Q5',root)
                        # Alternate bindings are recorded separately and are not extra roots.
                        details.setdefault(root,[]).append([ia,ib,vals])
                        if code not in out:
                            out[code]=row;source[code]=[alt,ia,ib]
                    labels=[(q,y)for q,y in obs['labels']if q['op']=='stock'and q['phase']=='D']
                    for name in ('Vigor','Weak','Frail','Strength'):
                        group=[(q,y)for q,y in labels if q['subject']==name]
                        if len(group)!=3:continue
                        levels=[td.power(line,h,name)['stock']for h in (1,2,4)]
                        if not any(levels) and name!='Strength':continue
                        row,=timeline_export(r,dict(obs,labels=group),alt,pr)
                        # The supervised positive-stock event omits negative levels. The raw
                        # clock audit requests actual signed stock, unconditionally.
                        for h,u in zip((1,2,4),levels):row['frames'][str(h)]['answer']=u
                        code=('Q6',root)
                        if code not in out:
                            out[code]=row;source[code]=[alt,name]
                        break
    for code,y in out.items():
        val=[v['answer']for v in y['frames'].values()]
        cost[code[0],len(set(val))>1]+=1
    print(cost,flush=True)
    save(V/'audit/timelines2.gz',dict(bindings=details,sources=[[list(k),v]for k,v in source.items()]))
    for f in (W/'deliver').iterdir():
        if f.name!='timeline.jsonl':put(W/'exports2'/f.name,f.read_bytes())
    put(W/'exports2/timeline.jsonl',b''.join(orjson.dumps(r)+b'\n'for r in out.values()))
if __name__=='__main__':timelines()
