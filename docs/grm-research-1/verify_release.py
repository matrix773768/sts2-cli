"""Offline read-only verification. Requires Python 3.10+; NumPy only for the optional raw exam recount."""
import csv,json,sys,gzip,hashlib,argparse,io
from pathlib import Path
from collections import defaultdict,Counter
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
def workspace(folder):
    return folder.parents[2] if folder.parent.name=='docs' else folder.parent
def default_data(folder):
    return workspace(folder)/'sts2-assets/experiment-logs/grm-research-1/night01'
def digest(path):
    h=hashlib.sha256()
    with path.open('rb')as f:
        for chunk in iter(lambda:f.read(4194304),b''):h.update(chunk)
    return h.hexdigest()
def read(path):
    return json.loads(gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes())
def csvs(x,name):
    with (x/('tables/'+name+'.csv')).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def guarded(root,key):
    p=root/key
    assert key==p.relative_to(root).as_posix() and '..'not in Path(key).parts and ':'not in key
    assert p.is_file()and not p.is_symlink()and root.resolve()in p.resolve().parents,key
    return p
def verify_index(root,records):
    for name,(size,h)in records.items():
        p=guarded(root,name)
        assert p.stat().st_size==size and digest(p)==h,name
    return [len(records),sum(z[0]for z in records.values())]
def receipts(x):
    seal=read(x/'SEAL.json')
    assert digest(x/'MANIFEST.json')==seal['manifest']
    manifest=read(x/'MANIFEST.json')
    stats=verify_index(x,manifest['local'])
    assert stats==seal['local_count_bytes']
    ext=read(x/'EXTERNAL.json.gz')
    assert manifest['external_sha']==digest(x/'EXTERNAL.json.gz')
    assert ext['scope']=='sts2-assets/experiment-logs/grm-research-1/night01'
    assert seal['external_count_bytes']==[len(ext['files']),sum(t[0]for t in ext['files'].values())]
    for k in ('plan','freeze'):
        assert digest(x/(k+'.json'))==(x/(k+'.sha256')).read_text().split()[0]==seal[k]
    for row in (x/'handoff/SHA256SUMS').read_text('utf8').splitlines():
        h,name=row.split(maxsplit=1)
        assert digest(guarded(x/'handoff',name))==h
    k=read(x/'freeze.json')
    assert k['selection']==digest(x/'candidate-lock.json')
    assert all(digest(guarded(x,p))==h for p,h in k['code'].items())
    assert all(h==ext['files'][p][1]for p,h in {**k['weights'],**k['recipes']}.items())
    assert read(x/'STATE.json')['closed']
    return stats,ext['files']
def examples(x):
    assert Path(__file__).resolve().parent==x.resolve()
    from api import words
    from cpu import run
    from lesson import truth,Question
    n=0
    for z in read(x/'exam-examples.json')['cases']:
        answer=truth(Question(**z['question']),z['world'])
        assert answer==z['truth']
        for r in z['evidence']:
            log=[];result=run(r['action'],z['world'],trail=log)
            assert result._asdict()==r['meter']
            assert json.loads(json.dumps(log))==r['trace']
            assert words(r['action'])==r['program']
            n+=1
    return n
def local_recount(x):
    cfg=read(x/'freeze.json')
    main=read(x/'revealed.json')
    rows=csvs(x,'exam-cells')
    table=defaultdict(list)
    for r in rows:
        if int(r['step'])!=cfg['steps'][-1]:continue
        if r['group'].startswith(('early|','late|')):
            assert int(r['n'])==160
            table[r['arm'],int(r['seed'])].append(int(r['hit']))
    v={}
    for method in cfg['arms']:
        vals=[table[method,k]for k in cfg['seeds']]
        assert all(len(s)==main['core_cells']for s in vals)
        n=sum(map(sum,vals))
        d=len(vals)*160*main['core_cells']
        assert abs(100*n/d-main['arms'][method]['core'])<1.e-8
        v[method]=[n,d]
    return v
def regenerate(x,d):
    # Retrospective byte check of the one original fixture in memory only. No new seeds, scores or fitting.
    from rebuild_fixture import make,roots
    assert (x/'make_data.py').read_text('utf8').split('import random',1)[1].split('def write_public()',1)[0].strip()==(x/'rebuild_fixture.py').read_text('utf8').split('import random',1)[1].strip()
    plan=read(x/'plan.json')
    k=d/'vault/random.key';original=d/'vault/data.gz'
    assert digest(k)==plan['vault']['key']and digest(original)==plan['vault']['data']
    seed=int.from_bytes(k.read_bytes(),'little')
    payload=make(True,seed,*plan['args'])
    buf=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()
    assert buf==gzip.decompress(original.read_bytes())
    ids=list(roots(payload))
    assert len(ids)==len(set(ids)) and not set(ids).intersection(read(d/'visible/roots.gz'))
    assert plan['vault']['root_digest']==hashlib.sha256(json.dumps(sorted(ids),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    return len(ids)
def recount(x,d):
    # Full recorded answer and numeric replay from a read-only checkout. No training or candidate invocation.
    import numpy as np
    from cpu import run
    from api import Question
    from lesson import truth
    from itertools import chain
    cfg=read(x/'freeze.json');seal=read(x/'plan.json')['vault'];h=d/'accept'
    bank=d/'vault/data.gz'
    assert digest(bank)==seal['data']
    z=read(bank)
    main=[];extra=[];parts=defaultdict(list)
    for key in sorted(z['panel']):
        rows=z['panel'][key]
        if key.startswith(('early|','familiar|')):extra.extend(rows[:4])
        parts[key].extend(range(len(main),len(main)+len(rows)))
        main.extend(rows)
    for key in sorted(z['pairs']):
        for cases,marks in z['pairs'][key]:
            parts['four|'+key].extend(range(len(main),len(main)+4))
            main.extend(cases)
    words={}
    for w,topic in z['adapt'].items():
        words[w]=list(chain.from_iterable(v for k,v in topic.items()if k!='support'))+extra
    for q,world,y in chain(main,*words.values(),*(p['support']for p in z['adapt'].values())):
        assert truth(Question(*q),world)==y
    saved=read(h/'predictions.json');scored=read(h/'scores.json')
    expected={(r['arm'],int(r['seed']),int(r['step']),r['group']):(int(r['hit']),int(r['n']))for r in csvs(x,'exam-cells')}
    got=0;sign=set()
    for name,code_hash in saved['files'].items():
        kind,arm,s,t,file=name.split('/')
        assert kind=='output'and arm in cfg['arms']and int(s)in cfg['seeds']and int(t)in cfg['steps']
        path=guarded(h,name)
        assert digest(path)==code_hash
        f=(Path('scored')/arm/s/t/file).with_suffix('.npz').as_posix()
        score=guarded(h,f)
        assert digest(score)==scored['files'][f]
        calls=main if file=='general.gz'else words[file[1:].split('-')[0]]
        codes=read(path)['code']
        with np.load(score,allow_pickle=False)as a:
            meters=np.asarray([tuple(run(c,z[1]))for z,c in zip(calls,codes,strict=True)],np.int64)
            y=np.array([z[2]for z in calls])
            right=(meters[:,0]==y)&(meters[:,1]==0)
            assert np.array_equal(meters,a['m'])and np.array_equal(y,a['truth'])and np.array_equal(right,a['hit'])
        if calls is main:
            for k,u in parts.items():assert expected.pop((arm,int(s),int(t),k))==(int(right[u].sum()),len(u))
        got+=len(calls);sign.add(f)
        if len(sign)%200==0:print('reconstructed',len(sign),got,flush=True)
    assert not expected and sign==set(scored['files'])and got==saved['rows']==scored['rows']==read(x/'revealed.json')['verified']
    return got
def main():
    if not __debug__:raise RuntimeError('Use a Python interpreter without -O')
    p=argparse.ArgumentParser()
    p.add_argument('--data',type=Path,default=default_data(HERE))
    p.add_argument('--external',action='store_true')
    p.add_argument('--regenerate',action='store_true')
    p.add_argument('--recount',action='store_true')
    options=p.parse_args()
    stats,assets=receipts(HERE)
    print('checked local',stats,'examples',examples(HERE),'core',local_recount(HERE),flush=True)
    if options.external:print('checked external',verify_index(options.data,assets),flush=True)
    if options.regenerate:print('reconstructed original roots',regenerate(HERE,options.data),flush=True)
    if options.recount:print('replayed',recount(HERE,options.data),flush=True)
if __name__=='__main__':main()
