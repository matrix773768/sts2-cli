from entry1 import *
from statistics import median
def main():
    safe();gc.disable()
    counts=Counter();n=0;ids=set()
    for stage in ('one','elite'):
        for ref in read(CD/stage/'analysis.json')['blocks']:
            for row in load(ref)['rows']:
                if row['arm']!='A' or row['status']!='FULL':continue
                assert row['env'] not in ids;ids.add(row['env']);n+=1
                t=load(row['bundle'])['trace'];seen=set()
                for action in reversed(t['rows']):
                    for msg in reversed(action['events']):
                        if msg=='C':seen.add('clock')
                        elif msg.split()[0] in ('manual','auto') and 'clock' in seen:
                            seen.update(tags(msg.split()[1]))
                counts.update(seen-{'clock'})
    assert n==1024
    med={k:median([v for h,v in counts.items() if h.startswith('id/')==k]) for k in (False,True)}
    cfg=dict(n=n,counts=counts,med=[med[False],med[True]],rules=frozen_rules(),source=pin(CD/'closed.json'),proxy='actual play then real C',code=sha(D1/'entry1.py'))
    print(put(Z/'prior.json',cfg),med,len(counts));emit('prior.json',cfg)
if __name__=='__main__':main()
