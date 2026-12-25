"""Audit actual queue service and non-first choices after the root action.
Only for the archived TRACE-1 schema. This does not resimulate alternate queues.
"""
import argparse, csv, gzip, hashlib, json, sys
from collections import Counter, deque
from pathlib import Path

PIN='258fd27f5bf2e7a9584067476dda9b100dd4823168ec2440a629ed96cfcc8b83'
def check(b):
    if not b:
        raise ValueError('TRACE-1 audit mismatch')

def measure(run):
    orders={}
    dist={0:0}
    q=deque()
    edges,waiting,complete=Counter(),Counter(),Counter()
    served=[]
    active=None
    finished=False
    n=0
    for ev in run['events']:
        kind,t=ev['type'],ev['at']
        if kind=='init':
            orders[0]=ev['order']
            q.extend((0,c) for c in orders[0])
        elif kind=='order':
            orders[t]=ev['order']
        elif kind=='push':
            check(not ev['front'] and ev['code'] in orders[t][1:])
            q.append((t,ev['code']))
        elif kind=='pop':
            active=q.popleft()
            check(active==(ev['parent'],ev['code']) and len(q)==ev['size'])
            served.append(active[0])
        elif kind=='step':
            p,c=ev['parent'],ev['code']
            check(t==n+1 and c in orders[p])
            if active is not None:
                check(active==(p,c))
                active=None
            else:
                check(c==orders[p][0])
            dist[t]=dist[p]+int(p!=0 and c!=orders[p][0])
            edges[min(2,dist[t])]+=1
            n+=1
        elif kind=='stop' and ev['why']!='budget':
            complete[min(2,dist[t])]+=1
        elif kind=='finish':
            check(list(q)==[tuple(x[:2]) for x in ev['queue']])
            for p,c in q:
                waiting[min(2,dist[p]+int(p!=0 and c!=orders[p][0]))]+=1
            finished=True
    check(finished and not active)
    return [n,len(served),max(served),len(q),sum(p<=48 for p,c in q)] + [
        ct[i] for ct in (edges,complete,waiting) for i in range(3)]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    raw=parser.parse_args().trace.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==PIN)
    runs=json.loads(gzip.decompress(raw))['runs']
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['run','edges','attempts','latest_parent','queued','queued_from_first48']+
        [group+'_'+s for group in ('edge','stop_ex_budget','waiting') for s in ('0','1','2plus')])
    for key in ('AP','ARef','BP','BW48','CP','CW48','DP'):
        out.writerow([key]+measure(runs[key]))
if __name__=='__main__':
    main()
