"""De-identified paired matrix. Consecutive cluster IDs preserve original ancestor order."""
from session import *
def main():
    guard(late=True);v=read(P/'verified.json')
    records=obj(open_pin(v['second']))['rows']
    ids=sorted(set(t['seed'] for t in records))
    by=defaultdict(dict)
    for t in records:by[t['seed'],t['room']][t['name']]=t
    rows=[]
    for (s,g),data in sorted(by.items()):
        item=dict(cluster=ids.index(s),room=g)
        for n in ('P0',*NAMES):
            t=data[n];assert (t['Y']>0)==bool(t['win'])
            for k in ('Y','potions','fairy','lizard'):item[f'{n}_{k}']=t[k]
        rows.append(item)
    assert len(rows)==v['pairs'] and len(ids)==v['ancestors']
    table('paired.csv',rows)
    manifest=read(LOCK);emit('plan.json',manifest)
    probes=read(open_pin(manifest['gpu']));b=read(open_pin(manifest['native']))
    previous,=(R/'pilot').glob('gpu*/report.json')
    emit('pilot.json',dict(native=b,accelerated=probes,scatter=read(previous),donors=pin(R/'pilot/parents.json.gz')))
    print(len(rows),len(ids),flush=True)
if __name__=='__main__':main()
