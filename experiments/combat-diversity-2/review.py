"""Offline access to one already verified trajectory. Never dispatch or rescore a fight."""
from trajectory import *
from observe import paths
import tempfile
def fetch(unit):
    t,i,stage=next((t,i,k) for k in (*STAGES,'pilot') if (Z/k/'verified.json').is_file() for i,t in enumerate(plan(k)) if t['unit']==unit)
    p=Z/stage/'verified.json'
    if (L/'archive.json').exists():
        archive=read(L/'archive.json')
        a=load(archive['closed']);assert archive['meta']==a
        assert a['results']['manifest.json'][1]==sha(L/'manifest.json')
        ledger=read(L/'manifest.json')['ledger']
        for k in [stage+'/verified.json','base.json',stage+'.json','lock.json','offset.json','build/active.json']:
            assert pin(Z/k)==ledger[k]
    v=read(p)
    g=load(v['parts'][i//24]);r=g['rows'][i%24]
    x=verified(g['refs'][i%24],r)
    assert x['assignment']==t and r['full']
    return x,r
def replay(x,r):
    q,m,_=expected(x['assignment']);assert m==x['source']
    w=x['answer']['world']
    req=dict(seed=q['seed'],prefix=[],tape=w['tape'],
             paths={str(v['step']):paths(v) for v in w['search_log']})
    # Disposable request only. All study and parent directories are read-only.
    with tempfile.TemporaryDirectory(prefix='cd2-tape-') as folder:
        slot=Path(folder)/'request';slot.write_bytes(packed(q))
        p=subprocess.run([str(binary('witness'))],env=dict(os.environ,CD2_SLOT=str(slot)),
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
