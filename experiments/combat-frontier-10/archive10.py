"""Validate inputs, inventory external data twice, seal and check local ZIP and staged blobs."""
from lab10 import *
sys.path.insert(0,str(F7))
import archive7 as a
def inputs():
    count=0
    for f in D.glob('*.json'):
        data=get(f)
        if isinstance(data,dict) and 'inputs'in data:
            verify(f.stem);count+=len(data['inputs'])
    original=get(D9/'FROZEN.json')
    for k,v in original['inputs'].items():assert digest(ROOT/k)==v
    for k in ('f5.exe','input.json','pin.json'):
        assert digest(H/'build/f8'/k)==digest(G/'build/f8'/k)==digest(Z/'clean/cold7'/k)
    assert digest(H/'build/f8/q3.exe')==get(W9/'bin/q3.json')['sha']
    old=get(H.parents[1]/'combat-frontier-5/run01/deps.json')
    for key,base in [('code',R),('assets',ROOT/'sts2-assets')]:
        for name,v in old[key].items():assert digest(base/name)==v,name
    print('verified',count,len(original['inputs']),len(old['code']),len(old['assets']),flush=True)
def freeze():
    inputs()
    assert len(rows(D/'FIGHTS.csv'))==1386 and len(rows(D/'HISTORICAL.csv'))==72
    assert len(rows(D/'results.csv'))==3824 and len(rows(D/'picks.csv'))==2304
    assert get(D/'BATTLECHECK.json')['counts']['submitted']==1386
    assert len(rows(D/'HIDDEN.csv'))==36 and len(rows(D/'COMPUTE.csv'))==462
    assert len(rows(D/'LEARNING.csv'))==48 and len(rows(D/'PAIRS.csv'))==230
    assert len(rows(D/'DECISIONS.csv'))==18 and len(rows(D/'DETAIL.csv'))==239
    assert (D/'INDEPENDENT.json').is_file()
    assert get(D/'CLOSING.json')['rehydrated']==240
    assert get(D/'REFERENCE-CHECK.json')['fullSemantic']==154
    assert get(D/'CONFIDENCE.json')['tickets']==3904
    assert len(rows(D/'FORK.csv'))==201
    assert len(rows(D/'INVENTORY.csv'))==4
    assert get(H/'rust.json')['source']==digest(W/'src/flows.rs')
    assert get(H/'rust.json')['sha']==digest(H/'build/f8/flows.exe')
    files=sorted([p for p in E.iterdir()if p.is_file()]+[p for p in D.iterdir()if p.suffix in ('.csv','.json')])
    pin('FROZEN',dict(sealed='all technical evidence. Code, dated locks and tables; prose and archive manifests outside the self-hash.',
        upstream=BASE,formal='unchanged',runner='no further experiment jobs',check='independent review before commit'),files)
def main(k):
    a.W=W;a.H=H;a.D=D;a.X=E
    a.BUNDLE=ROOT/'CombatLab25/COMBAT-FRONTIER-10-LIGHT.zip';a.inputs=inputs
    assert __debug__ and not os.getenv('F7_SPACE')
    {'inputs':inputs,'freeze':freeze,'census':a.census,'seal':lambda:a.close(True),'check':lambda:a.close(False),
     'light':lambda:a.pack(False),'pack':lambda:a.pack(True),'lint':lambda:print(len(a.small())),'staged':a.staged}[k]()
if __name__=='__main__':main(sys.argv[1])
