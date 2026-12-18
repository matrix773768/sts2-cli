"""Time repeated retrieval from in-memory indices, separated from building or decoding stock."""
from cd import *
import gc
def main():
    safe(True);roster=read(Z/'roster.json');lock=read(Z/'lock.json')
    f=load(read(Z/'design.json')['maps']);planned=load(lock['dispatch'])
    by={x['unit']:x for x in planned}
    gc.disable();rows=[];pair_rows=[];stat=[];members=[]
    for a,ref in [('natural',roster['eligible']),('open',roster['groups'])]:
        start=time.perf_counter();cpu=time.process_time()
        if a=='natural':index=[(u,h,m) for u,p,j,h,_,m,*_ in load(ref)]
        else:index=[(u,*items[3]) for u,p,j,items in load(ref)]
        decode=dict(wall=time.perf_counter()-start,cpu=time.process_time()-cpu)
        pilot={t['i'] for t in read(Z/'design.json')['pilot'] if t['arm']==a}
        assert len(pilot)==16
        mset=[];lookup={i:(h,p) for i,h,p in index}
        for tag in FOCUS:
            key=a+'-'+tag
            n=10 if a=='open' else 40
            start=time.perf_counter();cpu=time.process_time()
            for _ in range(n):
                good=defaultdict(list)
                for i,h,p in index:
                    if i not in pilot and p.get(tag):good[h].append(i)
                ranked=sorted(good,key=lambda h:digest('B-draw',key,h))[:lock['m']]
                ids=[min(good[h],key=lambda i:digest('B-rep',a,h,i)) for h in ranked]
            cpu=(time.process_time()-cpu)/n
            elapsed=(time.perf_counter()-start)/n
            actual=[by[k]['i'] for k in lock['B'][key]];assert ids==actual and len(set(ranked))==len(ids)
            mset.append(set(good))
            pairs=Counter();sides=[Counter(),Counter()]
            for u,i,h in zip(lock['B'][key],ids,ranked,strict=True):
                assert lookup[i][0]==h
                p=lookup[i][1][tag];pairs.update(map(tuple,p))
                for j in range(2):sides[j].update({v[j] for v in p})
                members.append(dict(unit=u,cell=key,key=i,canonical=h,pairs=p))
            for (l,r),count in pairs.most_common():
                pair_rows.append(dict(cell=key,giver=l,user=r,selected=count))
            rows.append(dict(cell=key,n=len(ids),eligible=len(good),reps=n,cpu=cpu,wall=elapsed,
                 cpu_ms_per_entry=1000*cpu/len(ids),wall_ms_per_entry=1000*elapsed/len(ids),
                 index_load_cpu=decode['cpu'],index_load_wall=decode['wall'],provider=sides[0],receiver=sides[1]))
        stat.append(dict(arm=a,inventory_overlap=len(mset[0]&mset[1]),distinct_either=len(set.union(*mset)),
               selected_overlap=len(set(lock['B'][a+'-block'])&set(lock['B'][a+'-exhaust']))))
    assert len({x['unit'] for x in members})==255
    emit('retrieval.json',dict(samples=rows,stock=stat,lock=pin(Z/'lock.json')))
    table('members.csv',members);table('selected_pairs.csv',pair_rows)
    print([(v['cell'],v['cpu_ms_per_entry']) for v in rows],stat)
if __name__=='__main__':main()
