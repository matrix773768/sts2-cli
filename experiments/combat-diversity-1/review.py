"""Offline access to one already verified trajectory. Never dispatch or rescore a fight."""
from cd import *
from rp_read import raw
from rp_repair import live_binary
from entrance import material
from observe import paths
import tempfile
def fetch(unit):
    v=read(Z/'main/verified.json')
    if (L/'archive.json').exists():
        meta=read(L/'manifest.json')
        assert pin(Z/'main/verified.json')==meta['ledger']['main/verified.json']
        assert pin(Z/'lock.json')==meta['ledger']['lock.json']
    tasks=load(read(Z/'lock.json')['dispatch'])
    i,=[i for i,t in enumerate(tasks) if t['unit']==unit]
    g=load(v['parts'][i//24]);r=g['rows'][i%24]
    x=raw(g['refs'][i%24],r)
    assert x['assignment']==tasks[i] and r['full']
    return x,r
def replay(x,r):
    q,m,_=material(x['assignment']);assert m==x['source']
    w=x['answer']['world']
    req=dict(seed=q['seed'],prefix=[] if q['standard'] else q['prefix'],tape=w['tape'],
             paths={str(v['step']):paths(v) for v in w['search_log']})
    # Disposable request only. All study and parent directories are read-only.
    with tempfile.TemporaryDirectory(prefix='cd1-tape-') as folder:
        slot=Path(folder)/'request';slot.write_bytes(packed(q))
        p=subprocess.run([str(live_binary('witness'))],env=dict(os.environ,CD1_SLOT=str(slot)),
            input=packed(req)+b'\n',stdout=subprocess.PIPE,check=True,timeout=90)
    actual=orjson.loads(p.stdout)
    assert sig(actual)==r['trace'] and actual==x['trace']
def main(unit,*args):
    assert __debug__
    x,r=fetch(unit)
    if '--replay' in args:replay(x,r)
    v=x['answer']['world']['settled'][0]
    print(unit,x['assignment']['arm'],v['enc'],v['hp'],v['win'],r['nested'],r['trace'])
    print('opening',x['trace']['first'])
    c=0
    for i,row in enumerate(x['trace']['rows']):
        print(i,row['turn'],row['name'],'C',list(range(c,c+len(row['cs']))),row['events'])
        c+=len(row['cs'])
    assert c==len(v['cs'])==r['cs']
    if '--root' in args:
        t=int(args[args.index('--root')+1])
        print(next(y for y in x['answer']['world']['search_log'] if y['step']==t))
    if '--C' in args:
        k=int(args[args.index('--C')+1])
        print('C and permanent deck',v['cs'][k],x['answer']['world']['audit_root_public']['deck'])
if __name__=='__main__':main(*sys.argv[1:])
