"""Independent release check over receipts, shard catalogs, mmap rows and published counts."""
from night import *
import csv,hashlib,gc
from dataset import Dataset,VIEW
from library import split
def coverage(v):
    verified={};bytes_by_source=Counter();checks=defaultdict(Counter)
    for sub in sorted((X/'validation').glob('*/*.json')):
        r=read(sub)
        assert r['code']==sha(HERE/'rp_audit.py')
        checks[sub.parent.name].update(r['counts'])
        for item in r['parts']:
            assert item['path'] not in verified
            verified[item['path']]=item
    assert len(verified)==len(v.index['shards'])
    assert all(verified[p['path']]==p for p in v.index['shards'])
    for k,a in checks.items():
        assert a['physical']==v.index['sources'][k]['physical']
        assert a['C']==v.index['sources'][k]['C']+v.index['sources'][k].get('repeat_C',0)
    assert sum(a['packets'] for a in checks.values())==74512
    return checks
def parent_projection(v):
    f,p=v.fights,v.points;dup=set();nf=nc=ni=nt=0
    guard=obj(X/'design/partition.json.gz')
    pairs=set(guard['roles']['paired']);known=guard['roles']['OS1']
    future=set(sum((seeds for k,seeds in guard['roles'].items() if k in ('natural','diagnostic','reserved','engineering','probe','third')),[]))
    worlds=[];seeds=set();repeats=0;probes=Counter();bad=[];trials=Counter();used=set()
    for part,ref in enumerate(v.index['shards']):
        if part%160==0:
            gate(2000000000,True);gc.collect()
            if part%800==0:print(part,nf,nc,flush=True)
        receipt=read(open_pin(ref))
        kind=receipt['kind'];ex=receipt['extra'];index=obj(open_pin(receipt['index']))
        if kind=='fresh':
            worlds.extend(ex['seeds'])
            assert sorted([a[0] for a in index['parents']]+[a[0] for a in ex['issues']])==sorted(ex['seeds'])
        if kind.startswith('third-'):
            for r in index['parents']:
                parent=r[0][0];assert parent not in used;used.add(parent)
            for s,reason,detail in ex['issues']:
                assert s not in used
                used.add(s)
        for case in ex.get('issues',[]):bad.append([kind,case])
        for j,reason,*other in ex.get('excluded',[]):
            if reason=='unresolved':bad.append([kind,index['parents'][j]])
        with np.load(open_pin(receipt['cache']),allow_pickle=False) as archive:
            vals=archive['values'];tab=archive['table'];nrows=archive['meta'];ptr=archive['ptr'];to=archive['to']
            assert np.array_equal(v.table[nt+1:nt+len(tab)],tab[1:])
            assert np.array_equal(v.indices[ni:ni+len(vals)],vals+nt)
            local=[];new=[];battles=[]
            for j,b in enumerate(index['fights']):
                k=b['trace']
                if k in dup:repeats+=1;continue
                dup.add(k);seeds.add(b['seed'])
                x=f[nf]
                assert x['trace'].tobytes().hex()==k and x['entrance'].tobytes().hex()==b['entrance']
                assert x['build'].tobytes().hex()==b['build']
                assert x['seed']==b['seed'] and x['shard']==part and x['ordinal']==j and x['off']==nc
                assert v.label('source',x['source'])==kind and v.label('split',x['split'])==b['partition']
                assert v.label('enc',x['enc'])==b['enc'] and v.label('policy',x['policy'])==b['policy']
                assert v.label('room',x['room'])==b['room']
                if kind in ('paired','pairtrials'):assert b['seed'] in pairs
                if kind=='pairtrials':
                    assert b['policy']!='P0';trials[b['policy']]+=1
                else:assert b['policy']=='P0'
                assert int(x['act'])==(3 if kind.startswith('third-') else 2)
                assert (int(x['y']),int(x['n']),int(x['td']))==(b['Y'],b['C'],b['TD'])
                for pos,obs in enumerate(b['obs']):
                    assert p[nc]['obs'].tobytes().hex()==obs
                    local.append(b['first']+pos);new.append(nc);battles.append(nf);nc+=1
                nf+=1
            if local:
                source=nrows[local];m=p[new]
                assert np.array_equal(m['battle'],battles)
                assert np.array_equal(m['ptr'],ptr[local].astype(np.int64)+ni)
                assert np.array_equal(m['len'],np.diff(ptr)[local])
                assert np.array_equal(m['next'],np.where(to[local]>=0,np.asarray(new)+1,to[local]))
                for k,i in [('step',1),('h',2),('y',3),('groups',4),('rule',6)]:
                    assert np.array_equal(m[k],source[:,i])
            ni+=len(vals);nt+=len(tab)-1
    assert np.array_equal(v.table[0],np.zeros(16))
    assert (nf,nc,nt+1,ni)==(len(f),len(p),len(v.table),len(v.indices))
    assert trials=={'P1-MC':512,'P1-TD':512}
    assert not future&seeds and not future&set(worlds)
    assert worlds==guard['roles']['fresh'][:len(worlds)]
    assert used<=set(worlds)|set(known) and not set(worlds)&pairs
    assert len(used)==sum(t['extra']['assigned'] for t in (read(ASSET/h['path']) for h in v.index['shards']) if t['kind'].startswith('third-'))
    emit('quarantine.json.gz',bad)
    return dict(paths=nf,points=nc,worlds=len(seeds),fresh=len(worlds),extensions=len(used),
          fresh_prefix=sig(worlds),reserved=len(future),overlap=0,duplicates_across_files=repeats,issues=len(bad))
def independently_count(v):
    totals=defaultdict(Counter);buckets=defaultdict(set)
    labels=v.enums
    for f in v.fights:
        act=int(f['act']);policy=labels['policy'][f['policy']];sp=labels['split'][f['split']]
        room=labels['room'][f['room']]
        if room in ('Weak','Normal'):room='Ordinary'
        for group in ('all',room):
            key=(act,policy,sp,group)
            c=totals[key];c['all_fights']+=1
            n=int(f['n'])
            if n:
                buckets[key].add(int(f['seed']));c['fights']+=1;c['C']+=n;c['wins']+=int(f['win'])
                if f['td']:c['TD_C']+=n;c['TD_chains']+=1
    with (RES/'inventory.csv').open(encoding='utf8',newline='') as file:
        records=list(csv.DictReader(file))
    assert len(records)==len(totals)
    for row in records:
        key=(int(row['act']),row['policy'],row['partition'],row['room'])
        assert all(int(row[k])==totals[key][k] for k in ('all_fights','fights','C','TD_C','TD_chains','wins'))
        assert int(row['families'])==len(buckets[key])
    assert len(v.points)==sum(int(t['C']) for t in records if t['room']=='all')
    return len(records)
def main():
    gate(2000000000,True);fixed()
    v=Dataset(verify=True)
    assert read(RES/'coverage.json')['archive']==pin(v.path)
    a=coverage(v)
    check=parent_projection(v)
    n=independently_count(v)
    result=dict(measured=check,counts=a,cells=n,program=sha(HERE/'rp_verify.py'),validator=sha(HERE/'rp_audit.py'),
                report=sha(RES/'inventory.csv'),catalog=pin(v.path),allocation=pin(X/'production-end.json'),
                at=now().isoformat(),status='independent readback only; no confirmation or promotion')
    emit('verified.json',result)
    print(check,n)
if __name__=='__main__':main()
