"""Cold receipt reader. No imports from writers or old transactions."""
from pathlib import Path
import gzip,hashlib,json,sys,os
from collections import Counter
H=Path(__file__).resolve().parent
R=H.parents[1]
W=R.parent
J=W/'storage-6/run01'
PHASES=('copies','pred','cache','legacy','archive','cargo')
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for data in iter(lambda:f.read(1<<20),b''):h.update(data)
    return h.hexdigest()
def doc(p):
    p=J/p
    with (gzip.open(p,'rb')if p.suffix=='.gz'else p.open('rb'))as f:
        data=f.read(8*1024**2)
        assert not f.read(1)
        return json.loads(data)
def read6(where=J,live=False):
    assert __debug__ and where.resolve()==J and J.resolve()==J
    changes={};files={};totals=Counter();kinds={};batches=Counter();linked={};refs={}
    base=digest(J/'scope.json')
    def anchor(q):
        p=J/q;files[p.relative_to(J).as_posix()]=digest(p)
        return doc(p)
    for name in PHASES:
        plan=name+'.plan.gz'
        data=anchor(plan);folder=where/name;approved=anchor(folder/'approved.json')
        assert approved['inputs']==base and approved['hash']==files[plan]and name==data['phase']
        assert approved['source']==digest(J/'audit6.py')and approved['guard']==digest(J/'handles6.py')
        assert approved['writer']==digest(J/('v1/apply6.py'if name in ('copies','pred')else 'apply6.py'))
        q=data['rows'];n=0
        for k,h in data['witness'].items():assert refs.setdefault(k,h)==h
        count=len(list(folder.glob('*.checked')))
        assert len(list(folder.glob('*.intent.gz')))==len(list(folder.glob('*.ok.gz')))==count
        for i in range(count):
            p=folder/f'{i:04d}.intent.gz';b=folder/f'{i:04d}.ok.gz'
            intent=anchor(p);receipt=anchor(b);stamp=anchor(folder/f'{i:04d}.checked')
            assert receipt['link']==files[p.relative_to(J).as_posix()] and stamp['hash']==files[b.relative_to(J).as_posix()]
            assert intent['batch']==receipt['batch']==i and intent['first']==receipt['first']==n
            assert approved['hash']==intent['plan'] and stamp['n']==len(receipt['paid'])==len(intent['rows'])>0
            value=0
            for x,y in zip(intent['rows'],receipt['paid'],strict=True):
                assert x==q[n]=={k:v for k,v in y.items()if k!='after'}
                n+=1;r=x['before'];k=r[0];z=y['after']
                assert len(r)==11 and r[1]=='6602bf33' and r[3]==1 and r[6]&~8224==0
                assert k not in changes and r[2]not in linked and len(r[-1])==64
                assert not any(t in k.casefold()for t in ('solve','optimal','math','combat-deep','combat-kernel','combat-por','combat-night','outer-data-','outer-bv','outer-xl','panel-access'))
                assert k==Path(k).as_posix()and ':'not in k and '..'not in k.split('/')
                linked[r[2]]=k
                kind=x['reason'];v=kinds.setdefault(kind,Counter())
                if x['mode']=='drop':
                    assert z is None and name in ('copies','pred','cache')
                    saved=r[5];totals['deleted']+=saved;totals['drop_n']+=1
                    if live:
                        try:os.lstat(W/k)
                        except FileNotFoundError:pass
                        else:raise AssertionError(k)
                else:
                    assert name in ('archive','legacy','cargo') and x['mode']=='pack'
                    assert z[:5]==r[:5] and z[5]<=r[5]and z[6]==r[6]|2048 and z[7:]==r[7:]
                    saved=r[5]-z[5];totals['packed']+=saved;totals['pack_n']+=1
                    if live:assert digest(W/k)==r[-1]
                v['n']+=1;v['input']+=r[5];v['saved']+=saved;v['logical']+=r[4]
                changes[k]=y;value+=saved
            assert value==receipt['saved']==stamp['saved']
            batches[name]+=1
        assert n==len(q)==approved['n']
    assert not set(refs)&changes.keys()
    if live:
        for k,h in refs.items():assert digest(W/k)==h
    return dict(totals=totals,kinds=kinds,batches=batches,witnesses=len(refs),files=files),changes
def verify():
    ticket=doc(H/'receipt.json')
    assert ticket['seal']==digest(J/'closed.json')
    closed=doc('closed.json')
    for f,h in closed['external'].items():assert digest(J/f)==h,f
    for f,h in closed['delivery'].items():assert digest(R/f)==h,f
    result,changes=read6(live='--live'in sys.argv)
    assert result==doc('settle.json') and result['totals']==ticket['totals']
    end=doc('reconciled.json')
    assert end['start']-end['final']==sum(result['totals'][k]for k in ('deleted','packed'))
    assert end['start']-end['final']-ticket['overhead']==ticket['net']
    if '--lookup'in sys.argv:
        print(json.dumps(changes[sys.argv[sys.argv.index('--lookup')+1]],ensure_ascii=False))
    print('STORAGE-6',len(changes),ticket['net'],ticket['seal'])
if __name__=='__main__':verify()
