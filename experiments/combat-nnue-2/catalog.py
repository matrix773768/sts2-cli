"""Cold recount of distinct training menus from their exact public inputs."""
from bridge2 import *
import build1 as b
def reader():
    d=OUT/'count'
    if (d/'full.exe').is_file():return
    guard()
    src=(OUT/'reader/experiment.rs').read_text()
    src=b.replace(src,'println!("M {phase} {} {c}",m.len());',
        'println!("M {phase} {} {c} {} {}",m.len(),m.iter().filter(|a|a.m.state.won()).count(),write_state(s));')
    d.mkdir()
    save(d/'count.rs',src.encode())
    b.compile_one(d,'count',['--cfg','full','--extern','combat_math_engine=../reader/libcombat_math_engine.rlib','count.rs','-o','full.exe'])
def collect():
    reader()
    root=OUT/'real'
    orig=get(root/'source.gz')
    d=orig['rows']
    records={}
    for f in root.glob('*.jsonl'):
        for line in f.read_bytes().splitlines():
            q=json.loads(line)
            records[q['i']]=q
    full=defaultdict(list)
    comp=defaultdict(list)
    split=defaultdict(set)
    tall=Counter()
    worlds=defaultdict(Counter)
    visits=defaultdict(set)
    measured=[]
    with service('count','old') as h:
        for i,r in enumerate(d):
            if i%2000==0:
                print(i,len(d),flush=True)
                guard()
            full[r['public']].append(i)
            comp[sha(raw([r['code'],r['state']]))].append(i)
            w=worlds[r['master']]
            w['role']=r['split']
            w[r['room']]+=1
            rec=records[i]
            args=[rec['salt'],i,len(rec['L'])]
            for l in rec['L']:
                args.extend([l[j] for j in (7,13,8,9)]+[0])
            obs=send(h,'attest',r,*args)
            for l,v in zip(rec['L'],obs['M'],strict=True):
                p,n,c,won,*state=v
                assert l[1]==p and l[2]==n and l[10]==c
                assert len(state)==387 and (p>0 or state==r['state'])
                key=sha(raw([r['code'],r['state'],state]))
                if n>1:
                    tall['terminal']+=won
                    tall['invalid_labels']+=n-won-l[3]
                    assert n-won-l[3]>=0
                if l[3]:
                    visits[key].add(r['split'])
                    w['menus']+=1
                    w['candidates']+=l[3]
                    w['tickets']+=l[4]
                    split[r['split']].add(key)
                measured.append([i,p,key,n,won,l[3]])
    save('verified-menus.gz',measured)
    table('WORLDS.csv',[dict(world=sha(k.encode())[:16],split=x['role'],Normal=x['Normal'],Weak=x['Weak'],
                    menus=x['menus'],candidates=x['candidates'],tickets=x['tickets']) for k,x in sorted(worlds.items())])
    group=get('dev.gz')['groups']
    panels={r['rank']:r for part in group.values() for r in part}
    aliases=[r['rank'] for r in panels.values() if sha(raw([r['code'],r['state']])) in comp]
    t=base()
    assert not any(r['public'] in full for r in t.get(list(panels)))
    def count(index):
        return dict(unique=len(index),multiple=sum(len(v)>1 for v in index.values()),
                    across=sum(len(set(d[i]['split'] for i in v))>1 for v in index.values()))
    tags=orig['files']
    data=dict(experiment='REP12J train only',source=pin(root/'source.gz'),categories=orig['files'],source_files=sum(len(get('sources/'+f+'.gz')['files'])for f in tags),
         clusters=len(worlds),openings=len(d),raw=count(full),compact=count(comp),same_compact_dev=aliases,
         menus=len(visits),across_menu=sum(len(z)>1 for z in visits.values()),per_split={k:len(v) for k,v in split.items()},
         ordinary=sum(x['Normal'] for x in worlds.values()),weak=sum(x['Weak'] for x in worlds.values()),**tall)
    print(data)
    save(DOC/'SOURCE.json',data)
if __name__=='__main__':collect()
