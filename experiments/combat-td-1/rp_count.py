"""Preview only. Use completed shard receipts and count one unique trajectory once."""
from night import *
from library import room_group
def preview(names):
    gate()
    seen=set();groups=defaultdict(Counter);anc=defaultdict(set);byseed=defaultdict(set)
    for name in names:
        roots=sorted((X/'shards'/name).glob('*/ready.json'))
        for r in roots:
            d=read(r);assert d['kind']==name
            for v in obj(open_pin(d['index']))['fights']:
                if not v['C'] or v['partition']!='train' or v['act']!=2:continue
                k=room_group(v['room'])
                if v['trace'] in seen:continue
                seen.add(v['trace'])
                groups[k].update(C=v['C'],fights=1,TD=int(v['TD']))
                anc[k].add(v['seed'])
                if name in ('legacy','fresh','paired') or v['route']=='Legacy-A2':byseed[k].add(v['seed'])
        print(name,len(roots),{k:[z['fights'],len(anc[k]),z['C'],len(byseed[k])] for k,z in groups.items()},flush=True)
if __name__=='__main__':preview(sys.argv[1:])
