"""Read receipts, old native records and issued identities without importing host, benchmark or gate."""
from common import *
import brotli
from collections import Counter
from statistics import mean
from itertools import chain
def load_hash(p,h,n=None):
    z=p.read_bytes()
    assert sha(z)==h and (n is None or len(z)==n),p
    return orjson.loads(gzip.decompress(z) if p.suffix=='.gz' else brotli.decompress(z) if p.suffix=='.br' else z)
def sample(seed,j,tag,i):
    b=repr(('conditional-sample',str(seed)+':'+str(j),tag,i)).encode()
    return int.from_bytes(hashlib.blake2b(b,person=b'REP18_CHANCE0',digest_size=16).digest()[:8],'little')>>1
def key_check(v):
    tags={'b':['actual-intervention'],'c':['rep18-chance2-online-C'],'d':['rep18-chance2-por-contest-v1','rep18-chance2-por-open-v1']}
    n=0
    for lane,j,e,keys in v['keys']:
        assert 0<=e<=j<len(v['tape']) and len(keys)>0 and len(keys)%2==0
        assert any(keys==[sample(v['seed'],v['offset']+j,k,i) for i in (0,1)]*(len(keys)//2) for k in tags[lane])
        n+=len(keys)
    assert n==v['quotes']==v['passed']+v['rejected']
    assert v['passed']==v['b']+v['c']+v['d']
def label(f):
    return dict(step=f['entry_step'],entry=f['entry'],hp=f['hp'],loss=f['entry']-f['hp'],win=f['win'],potions=f['potions'],after=f['after'])
def old(x,p,src):
    assert len(x['items'])==len(x['raw'])
    for j,(v,(name,h,size)) in enumerate(zip(x['items'],x['raw'])):
        a=load_hash(p/name,h,size)
        w=a['world'];q=a['proof']
        assert w['world']==a['seed']==v['seed']
        assert a['verification']=='FULL' and a['verified'] and q['actual'] and q['outside']
        assert w['tape']==v['tape'] and w['status']==v['status'] and w['steps']==len(w['tape'])==v['steps']
        assert sig(w['ov_end'])==v['end'] and q['boundary']['end']==w['ov_end']
        assert q['boundary']['death']==(w['status']=='Death') and q['boundary']['steps']==v['offset']+w['steps']<=2500
        assert not a['result']['invalid']
        assert list(map(label,w['settled']))==v['labels']
        for k in 'bc':
            assert v[k]==q['counts'].get(k+'_passed',0)==q['counts'].get(k+'_submitted',0)
        z=w['por']
        assert z['mode']==2 and z['variant']==6 and z['cap']==192 and not z['counts'][0]
        assert q['extra']['passed']==q['extra']['submitted']==v['d']
        assert all(0<t['stats']['steps']<=192 and not t['stats']['invalid'] for t in w['search_log'])
        f,=w['settled']
        assert [t[1] for t in f['actions']]==w['tape']
        assert all(f[k]==q['settlement'][k] for k in ('hp','win','potions','after','cs','entry'))
        reference=src['settled'][j];n=reference['entry_step']
        assert all(f[k]==reference[k] for k in ('entry','before','room','enc','floor','boss'))
        assert n==a['offset']==v['offset'] and sig([a['seed'],src['tape'][:n]])==v['prefix']
        assert w['ov_fights'][0]['entry']==src['ov_fights'][j]['entry']
def trusted(task):
    s=task['seed']
    assert task['lane']=='fixed' and task['tag']=='Dfight'
    x=load_hash(Q/'runs/Dfight/private'/f"{task['i']}-source.br",task['digest'])
    d,=x['data']
    assert d['verified'] and d['seed']==s and len(d['world']['settled'])==task['battles']
    return d['world']
def basic(v):return {k:z for k,z in v.items() if k not in ('labels','train','evidence')}
def read_one(p,r,mode,v,task):
    ref=r['ref']
    x=load_hash(p/ref['path'],ref['hash'],ref['size'])
    is_full=mode in ('FROZEN','FULL')
    assert x['version']==v and x['schema']=='verify-fast/1'
    assert x['issued']==task==r['task'] and x['actual']==('FULL' if is_full else mode) and x['request']==mode
    assert x['exception'] is None and x['pending']==['block_gate'] and x['risks']==r['risks']
    assert len(x['items'])==r['units']==task.get('battles',1)
    assert sum(y['passed'] for y in x['items'])==r['quotes']
    assert r['cost'].get('train.requests',0)==(r['units'] if mode=='TRAIN' else 0)
    assert r['cost'].get('quotes_jobs',0)==(r['quotes'] if is_full else 0)
    if mode=='TRAIN':
        c=r['cost']
        assert c['train.steps']==c['train.prefix']+sum(y['steps'] for y in x['items'])
        assert c['train.hit']+c['train.create']==r['units']
    if mode=='FULL':
        c=r['cost']
        assert c.get('paired.sampled',0)==r['quotes']
        assert c.get('paired.requests',0)==c.get('paired.create',0)+c.get('paired.hit',0)
        assert c.get('act.create')==c.get('boundary.create')==r['units']
    for z in x['items']:
        assert z['seed']==task['seed'] and not z['conditional_labels']
        assert bool(z['evidence'])==is_full and bool(z['train'])==(mode=='TRAIN')
        if z['train']:assert z['train']['label_sha']==sig(z['labels'])
        assert (z['labels'] is None)==(mode in ['DEV','ONLINE'])
    assert bool(x['raw'])==is_full and r['size']==ref['size']+sum(y[2] for y in x['raw'])
    return x
def block(d,v,tasks):
    order=read(d/'issued.json')
    a=load_hash(d/'issued.json',read(d/'audit.json')['issued'])
    assert a==order and a['all']==tasks
    plan=read(d/'audit.json')['plan']
    chosen=audit_sample.draw([str(t['seed']) for t in tasks],a['block'],plan['salt'])
    assert chosen==plan and plan['k']==2
    labels={};summaries={};evidence={};cards=Counter();proofs=Counter()
    for m in ['FROZEN','FULL','TRAIN','DEV','ONLINE']:
        p=d/m;z=read(p/'elapsed.json')
        release=load_hash(p/'release.json',z['hash'])
        assert release['version']==v and release['purpose']=='benchmark' and release['request']==m and release['pending']==[]
        data=load_hash(p/'block.json',release['block'])
        assert data['mode']==m and data['version']==v and data['workers']==8
        assert data['evidence']==fh(d/'audit.json')
        assert z['wall']>=data['drain'] and data['main']['units']/z['wall']==z['rate']
        assert z['net']==sum(r['size'] for r in data['rows']+data['audits'])
        assert 0<z['cpu']<17*z['wall']
        fast=m in ('TRAIN','DEV')
        risk=set()
        for r in data['rows']:
            task=r['task'];seed=task['seed']
            x=read_one(p/'main',r,m,v,task)
            if x['risks']:risk.add(str(seed))
            items=x['items']
            if m=='FROZEN':
                for y in items:
                    key_check(y)
                    cards.update(units=1,rooms=len(y['rooms']),passed=y['passed'],rejected=y['rejected'],steps=y['steps'],
                        roots=y['roots'],search=y['searches'],prefix=y['offset'],multi=int((y['many'] or 0)>1),
                        dense=int(y['passed']>=64),long_prefix=int(y['offset']>=200),death=int(y['status']=='Death'),
                        fixed_projection=len(y.get('covered_fixed',[])))
                    cards.update(str(a)+'-'+b for a,b,_ in y['rooms'])
                labels[seed]=sig([i['labels'] for i in items])
                summaries[seed]=sig([basic(i) for i in items])
                evidence[seed]=sig([i['evidence'] for i in items])
            assert summaries[seed]==sig([basic(i) for i in items])
            if m in ('FROZEN','FULL','TRAIN'):assert labels[seed]==sig([i['labels'] for i in items])
            if m in ('FROZEN','FULL'):
                assert evidence[seed]==sig([i['evidence'] for i in items])
                root=(p/'main'/r['ref']['path']).parent
                for f,h,size in x['raw']:assert (root/f).stat().st_size==size and fh(root/f)==h
            proofs[m]+=r['quotes']
        assert sorted(x['task']['seed'] for x in data['rows'])==sorted(t['seed'] for t in tasks)
        for r in data['audits']:
            task=r['task'];seed=task['seed']
            x=read_one(p/'audit',r,'FROZEN',v,task)
            assert summaries[seed]==sig([basic(i) for i in x['items']])
            assert labels[seed]==sig([i['labels'] for i in x['items']])
            assert evidence[seed]==sig([i['evidence'] for i in x['items']])
            root=(p/'audit'/r['ref']['path']).parent
            for f,h,size in x['raw']:assert (root/f).stat().st_size==size and fh(root/f)==h
            cards[m+'_audit']+=len(x['items'])
        assert sorted(str(r['task']['seed']) for r in data['audits'])==(sorted(set(chosen['random_only'])|risk) if fast else [])
    assert len(set(proofs.values()))==1
    assert read(d/'match.json')['units']==cards['units']
    # Compare all forward FULL and frozen native payloads with the independent historical sources.
    # The reversed runs, rechecks and FULL must have identical labels and proof roots.
    if int(d.name[1:])%2==0:
        for t in tasks:
            src=trusted(t)
            for mode in ('FROZEN','FULL'):
                p=d/mode/'main'/str(t['seed'])
                old(read(p/'record.gz'),p,src)
    return dict(rows=cards,identity=sig(sorted(summaries.items())),labels=sig(sorted(labels.items())),proof=sig(sorted(evidence.items())))
def review(name):
    assert name=='checkF'
    f=T/name
    t=clock();v=sig(read(f/'identity.json'));lock=read(f/'lock.json')
    assert v==read(f/'drained.json')['version']==lock['version'] and lock['tier']=='L'
    assert not (HOME/'halt'/v).exists()
    groups=read(T/'input-census.json')['groups']
    assert lock['source']==fh(T/'input-census.json')
    inputs=groups[1]
    assert len(inputs)==len({r['seed'] for r in inputs})==128
    assert not {r['seed'] for r in groups[0]} & {r['seed'] for r in inputs}
    assert all(r['lane']=='fixed' for r in inputs)
    results=[]
    for j,h in enumerate(lock['blocks']):
        d=f/f'b{j}'
        assert fh(d/'issued.json')==h
        sel=inputs[(j//2)*64:(j//2+1)*64]
        x=block(d,v,sel)
        if j%2:assert all(results[-1][k]==x[k] for k in ('identity','labels','proof'))
        results.append(x)
        print(now(),name,j,x['rows']['units'],flush=True)
    assert len(results)==len(inputs)//32
    return dict(panel=name,at=now(),seconds=clock()-t,version=v,blocks=results)
if __name__=='__main__':
    begin=clock()
    assert sys.argv[1:]==['checkF']
    result=review('checkF')
    p=T/'independent.json'
    if p.exists():
        prior=read(p)['panels'][0]
        assert prior['version']==result['version'] and prior['blocks']==orjson.loads(raw(result['blocks']))
        print('sealed fixed readback OK',round(clock()-begin,2))
    else:put(p,dict(at=now(),panels=[result],seconds=clock()-begin,reader=fh(Path(__file__))))
