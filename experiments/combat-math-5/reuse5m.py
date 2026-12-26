"""Separate timing build. Bucket by the full non-HP context only after quoting."""
from ctx5 import *
from timed5m import query
def main():
    s=(Z5/'build/solo/code.rs').read_text()
    assert s.count('if let Some(&v)=self.correct.get(&(g,b))')==2
    s=s.replace('if let Some(&v)=self.correct.get(&(g,b))','let tick=Instant::now();if let Some(&v)=self.correct.get(&(g,b))')
    s=s.replace('self.count[6]+=1;return Ok(v)','return Ok(v)').replace('self.correct.get(&(g,b)){return Ok(v)','self.correct.get(&(g,b)){self.count[6]+=1;return Ok(v)')
    s=s.replace('self.count[6]+=1;\n                    let q=race','let q=race')
    s=s.replace('self.count[3]+=1;self.count[4]+=1;','self.count[3]+=1;')
    s=s.replace('self.correct.insert((g,b),v);','self.correct.insert((g,b),v);self.count[4]+=tick.elapsed().as_nanos()as u64;')
    gen5('profile',s);u=Engine5('profile');rows=[]
    try:
        for r in read(Z5/'dev.gz')+read(Z5/'new.gz'):
            n=r['name']
            for stage,arms in [('pilot',dict(K=12,S=13)),('screen'if (Z5/f'screen/{n}-C1.gz').exists()else 'study',dict(C1=10,K1=14,S1=15))]:
                for arm,mode in arms.items():
                    f=Z5/f'{stage}/{n}-{arm}.gz'
                    if not f.exists():continue
                    p=read(f)['p'];q=query(u,r,mode,2)
                    assert all(p[k]==q[k]for k in ['path','v','trigger','fallback'])
                    groups={};events=q.get('events',[])
                    for g,b,v in events:
                        key=(g[0],*map(bool,g[1:3]),*g[3:],*b)
                        groups.setdefault(key,set()).add(tuple(g[1:3]))
                    sizes=list(map(len,groups.values()));assert sum(sizes)==len(events)
                    times=[query(u,r,mode)['leaves']for _ in range(5)]
                    rows.append(dict(id=n,arm=arm,mode=arm if p['extra_nodes']else 'C1'if p['trigger']else 'D2',
                        queries=q['fast']+len(events),cache_hits=q['fast'],unique=len(events),groups=len(sizes),
                        varying_groups=sum(k>1 for k in sizes),varying_queries=sum(k for k in sizes if k>1),
                        max_thresholds=max([0]+sizes),unique_window_ns=sorted(times)[2]))
    finally:u.close()
    table(D5/'REUSE.csv',rows)
    print(len(rows))
if __name__=='__main__':main()
