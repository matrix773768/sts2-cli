"""Second reader. No policy import or episode generation. Validate the record before publishing a cache."""
from nbase import *
from concurrent.futures import ProcessPoolExecutor
import csv
BP=T/'fixed'
VERSION='fixed-panel/3/full'
def verify_one(v,x,b):
    assert x['master']==v['world_key'] and x['j']==int(v['j']) and x['origin']==v['origin']
    assert x['cell']==v['act']+'.'+v['room']
    key=cfg['contracts'][x['arm']]
    assert x['contract']==key and key==sig([VERSION,cfg['runtime'],cfg['arms'][x['arm']]])
    assert x['entry']==v['entry_key'] and x['key']==sig([v['entry_key'],v['source_ref'],v['world_key'],key])
    assert x['rank']==int(v['rank']) and x['entry_hp']==b['hp']
def group(args):
    m,digest=args;file=target/'receipts'/m[:2]/f'{m}.gz'
    assert fh(file)==digest
    d=read(file)
    assert m==d['master'] and d['source']==bindings[m]
    source,i,seed,path,h,size=d['source']
    out=[];unresolved=[];prior=0;last=-1;idx=0;seen=set()
    for packet in d['items']:
        x=packet['info'];v=rows[x['rank']-1];k=x['entry'];b=d['inputs'][k]
        verify_one(v,x,b)
        n=b['steps'];j=b['j']
        if j!=last:assert j>last and n>prior;idx=0;last=j
        assert b['seed']==seed==x['seed'] and idx==x['order'] and b['ref']==v['source_ref'];idx+=1
        assert b['j']==int(v['j']) and b['marker']==v['stratum']
        assert x['donor_win']==b['donor_win'] and x['stratum']==v['stratum']
        a=packet['ticket'];w=a['world'];arm=cfg['arms'][x['arm']]
        assert a['seed']==w['world']==seed and w['steps']==len(w['tape'])
        assert w['por']['mode']==2 and w['por']['variant']==6 and w['por']['cap']==arm['cap'] and not w['por']['counts'][0]
        assert w['audit_root_public']['board']['hp']==b['hp']
        e,=w['ov_fights'];assert e['step']==0 and e['enc']==v['enc'] and e['entry']['hp']==b['arrival']
        assert sig(e['entry'])==b['public']
        n0,ns,cpu,cyc=w['nrestore'];assert n0==prior and cyc>0;prior=n
        # Position, prefetched donor ID and policy are independently bound in indexcheck.py.
        assert (x['key'],x['arm']) not in seen;seen.add((x['key'],x['arm']))
        if not x['full']:
            assert a['status']=='ActionLimit' and n+w['steps']==2500 and not a['verified']
            unresolved.append(x['key']);out.append(x);continue
        assert n==a['offset']==x['source_steps'] and w['nrestore']==x['restore']
        assert a['verified'] and a['verification']=='FULL'
        f,=w['settled'];p=a['proof'];y=p['settlement'];t=p['trace'];end=p['boundary']
        assert f['entry_step']==0 and f['entry']==b['hp']==x['entry_hp'] and f['room']==v['room']
        assert p['outside'] and p['actual'] and y['status']=='verified'
        assert y['actions']==[q[2] for q in f['actions']]
        assert all(f[k]==y[k]for k in ('cs','hp','potions','entry','win','after'))
        assert t['world']==seed and t['entries'][-1]==[n,b['floor'],v['enc'],v['room'],b['boss'],b['hp']]
        assert t['settlements'][-1]==[n+w['steps']-1,y['hp']]
        assert [q for q in t['actions']if q[0]>=n]==[[s+n,c]for s,c,_ in f['actions']]
        assert [c for _,c,_ in f['actions']]==w['tape']
        assert end['steps']==w['steps']+n and end['end']==w['ov_end'] and end['death']==(a['status']=='Death')
        assert sig(t)==x['trace'] and sig(end)==x['boundary'] and sig(w['tape'])==x['tape']
        assert int(y['win'])==x['win']==int(not end['death']) and y['hp']==x['end']
        assert x['loss']==b['hp']-(y['hp'] if y['win'] else 0)
        assert x['drink']==y['potions'] and v['enc']==x['enc']==f['enc']
        assert a['policy_ns']==x['cost'] and x['cpu']==a['cpu'] and a['wall']==x['wall'] and a['service_s']==x['service']
        assert w['steps']==x['actions'] and len(w['search_log'])==x['decisions']
        counts=p['counts']
        for lane in ['b','c']:
            assert x[lane]==counts[lane+'_passed']==counts.get(lane+'_submitted',0)
            assert len(a['result'][lane+'_receipts'])==counts.get(lane+'_quotes',0)
        assert x['d']==p['extra']['submitted']==p['extra']['passed']
        log=w['search_log']
        assert sum(o['stats']['steps']for o in log)==x['steps']
        assert sum(o['stats']['invalid']for o in log)==x['invalid']
        assert all(o['stats']['steps']<=arm['cap']for o in log)
        assert x['tie']==sum('ntie' in o for o in log)
        for o in log:
            if 'ntie' in o:
                assert arm['ntie']
                old,new=o['ntie'];a1=o['options'][old];b1=o['options'][new]
                assert a1['end']==b1['end'] and b1['end']['terminal'] and b1['end']['hp']>0
                assert o['scores'][old]==o['scores'][new] and w['tape'][o['step']:]==b1['actions']
                assert o['nplan']['metrics'][old][1]>0==o['nplan']['metrics'][new][1]
        x.update(file=digest,origin_run=target.name,ref=v['source_ref'],stratum=v['stratum'])
        out.append(x)
    return out,len(unresolved)
def begin(p):
    global cfg,target,bindings,rows
    target=p;cfg=read(p/'spec.json')
    count=cfg['count'];pf=T/'pool/b2'
    assert cfg['inputs']==fh(pf/'verified.json')
    doc=read(pf/'done.json');assert doc['donors']==fh(pf/'map.gz')
    bindings=read(pf/'map.gz')
    f=pf/f'bound-v12/bound-{count}.csv'
    assert doc['files'][f.name]==fh(f)
    with f.open(encoding='utf-8-sig',newline='') as h:rows=list(csv.DictReader(h))
    assert len(rows)==count and cfg['entry_manifest']==sig(rows)
def verify(p,n=4):
    begin(p);meta=read(p/'done.gz')
    assert fh(p/'spec.json')==meta['spec'] and meta['hit']==fh(p/'hits.gz')
    cached=read(p/'hits.gz');refs={}
    for tag in cfg['refs']:
        old=p.parent/tag if (p.parent/tag).is_dir()else BP/tag
        q=read(old/'verified.json')
        assert q['done']==fh(old/'done.gz') and q['results']==fh(old/'matrix.gz')
        refs.update({v['key']:v for v in read(old/'matrix.gz')if v['full']})
    matrix=[];faults=0
    assert len(cached)==cfg['cached']
    for code,z in cached.items():
        assert z['full'] and z==dict(refs[code],arm=z['arm']) and z['key']==code
        verify_one(rows[z['rank']-1],z,dict(hp=z['entry_hp']))
        matrix.append(z)
    paths=meta['groups']
    admitted={}
    if paths:
        assert sum(1 for f in (p/'receipts').glob('*/*.gz'))==len(paths)
        with ProcessPoolExecutor(n,initializer=begin,initargs=(p,))as ex:
            for j,(vs,bad) in enumerate(ex.map(group,paths.items(),chunksize=3)):
                assert len({x['master']for x in vs})==1
                admitted[vs[0]['master']]=(len(vs),len(vs)-bad)
                matrix.extend(vs);faults+=bad
                if j%500==0:guard(500e6);print('verified',p.name,now(),j,len(paths),len(matrix),flush=True)
    assert len(matrix)==cfg['count']*len(cfg['arms'])
    assert len(set((q['rank'],q['arm'])for q in matrix))==len(matrix)==len({q['key'] for q in matrix})
    assert all(q['master']==rows[q['rank']-1]['world_key'] for q in matrix)
    matrix.sort(key=lambda z:(z['rank'],z['arm']))
    new=[]
    for f,dig in meta['costs'].items():
        path=p/'meter'/f;assert fh(path)==dig
        v=read(path);new.extend(v['new'])
    assert sorted(x[0]for x in new)==sorted(paths)
    assert sum(x[1] for x in new)+len(cached)==len(matrix)
    # Standard meter columns: master, attempted, wall since schedule, service, job CPU.
    # Qualified counts come from the checked FULL receipts, never a time column.
    assert all(admitted[x[0]][0]==x[1]for x in new)
    assert sum(admitted[x[0]][1]for x in new)+len(cached)+faults==len(matrix)
    h=put(p/'matrix.gz',matrix)
    put(p/'verified.json',dict(done=fh(p/'done.gz'),results=h,grade='FULL',unresolved=faults,
        reader=fh(Path(__file__)),entries=cfg['count'],attempts=len(matrix),new=len(matrix)-cfg['cached']))
    print(now(),h,len(matrix),len(cached),faults)
if __name__=='__main__':
    verify(BP/sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 4)
