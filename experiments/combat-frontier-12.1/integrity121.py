"""Dependencies for a complete cold instance, including all signed public sources."""
from lab121 import *
KEY='w0662Elite_0'
LOCKS=('start','scope','training','confirm','confirm2','choices')
def required():
    return dict(parent=F/f'models/{KB}/value.pt',model=W/'v4/models/M120/240.pt',no_pair=W/'v4/models/N120/240.pt',
        oldledger=F/'ledger.gz',kernel=W/'build/pr4.exe',decision=W/f'decisions/{KEY}.gz',version=E/'net121.py',
        native=W/f'tickets/accept/{KEY}.gz',instance=old.W/f'fixed/{KEY}.gz',inputs=W/'rosters/accept.gz',
        labels=W/f'examples/{KEY}.gz',updates=W/'v4/models/M120/train.gz',
        **{k:W/(k+'.json')for k in LOCKS})
def sample(paths):
    return {k:[p.stat().st_size,digest(p)]for k,p in paths.items()}
def verify(index,paths):
    for tag in required():
        if tag not in index:return 'omitted '+tag
        if tag not in paths or not paths[tag].is_file():return 'missing '+tag
        if digest(paths[tag])!=index[tag][1]:return 'digest '+tag
        if paths[tag].stat().st_size!=index[tag][0]:return 'size '+tag
    return 'ok'
def binding():
    a,b,c,d,e,z=[read(W/f'{p}.json')for p in LOCKS]
    assert a['sha']==digest(Path.home()/'Downloads/COMBAT-FRONTIER-12.1.zip')
    assert digest(W/'start.json')==b['start']
    assert digest(W/'scope.json')==c['scope']
    assert digest(W/'training.json')==d['train']
    assert e['previous']==digest(W/'confirm.json')==z['confirm']
    assert z['tickets']==digest(W/'rosters/accept.gz')
    for k,s in z['proof'].items():assert digest(W/f'decisions/{k}.gz')==s
    assert len(z['proof'])==96
    for k,s in e['code'].items():assert digest(E/k)==s
    for k,s in c['sources'].items():assert digest(W/k)==s
    for tag,s in d['weights'].items():
        if tag=='H':p=F/'evidence/beta.json'
        elif tag.startswith('F'):p=F/f'models/KB_{tag[1:]}_full/value.pt'
        else:p=W/f'v4/models/{tag}/240.pt'
        assert digest(p)==s
    assert digest(F/'closed.json')==a['baseline'][0]
    assert digest(F/'ledger.gz')==read(F/'closed.json')['sha256']
def faults():
    guard();binding()
    paths=required();index=sample(paths)
    damaged=bytearray(paths['model'].read_bytes());damaged[len(damaged)//2]^=1
    candidate=W/'versions/model.test-corrupt'
    put(candidate,bytes(damaged));trials={}
    for task,slot,repl in [('weight missing','model',None),('weight damaged','model',candidate),
                            ('wrong version','version',F12/'net12.py'),('trajectory missing','native',None),
                            ('lock swap','training',paths['choices']),('wrong probe','kernel',W/'build/pr3.exe')]:
        altered=paths.copy()
        altered[slot]=repl or W/'versions/absent'
        if task=='lock swap':altered['choices']=paths['training']
        outcome=[verify(index,r)for r in (paths,altered,paths)]
        assert outcome==['ok',('digest 'if repl else 'missing ')+slot,'ok']
        trials[task]=dict(path=slot,outcome=outcome,expected=index[slot],actual=sample({slot:repl})if repl else None,
            cmd='python -B integrity121.py',sample=KEY)
    save(W/'v4/fault/assets.gz',dict(files=index,trials=trials))
    print('faults',len(trials))
if __name__=='__main__':faults()
