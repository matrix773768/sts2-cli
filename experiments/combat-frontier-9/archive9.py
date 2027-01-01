"""Validate inputs, inventory external data twice, seal and check local ZIP and staged blobs."""
from f9 import *
sys.path.insert(0,str(F7))
import archive7 as a
def inputs():
    count=0
    for f in D.glob('*.json'):
        data=get(f)
        if isinstance(data,dict) and 'inputs'in data:
            verify(f.stem);count+=len(data['inputs'])
    original=get(V/'FROZEN.json')
    for k,v in original['inputs'].items():assert digest(ROOT/k)==v
    for k in ('f5.exe','input.json','pin.json'):
        assert digest(H/'build/f8'/k)==digest(G/'build/f8'/k)==digest(Z/'clean/cold7'/k)
    assert digest(W/'bin/q3.exe')==get(W/'bin/q3.json')['sha']
    old=get(H.parents[1]/'combat-frontier-5/run01/deps.json')
    for key,base in [('code',R),('assets',ROOT/'sts2-assets')]:
        for name,v in old[key].items():assert digest(base/name)==v,name
    print('verified',count,len(original['inputs']),len(old['code']),len(old['assets']),flush=True)
def freeze():
    inputs()
    assert len(rows(D/'FIGHTS.csv'))==924 and len(rows(D/'ALIGNED.csv'))==960
    assert len(rows(D/'TICKETS.csv'))==2368 and len(rows(D/'ROOT.csv'))==96
    assert get(D/'BATTLECHECK.json')['counts']['submitted']==924
    assert get(D/'INDEPENDENT.json')['menu']['menus']==2496
    assert len(rows(D/'HIDDEN.csv'))==12 and len(rows(D/'VERSUS.csv'))==154
    files=sorted([p for p in E.iterdir()if p.is_file()]+[p for p in D.iterdir()if p.suffix in ('.csv','.json')])
    pin('FROZEN',dict(sealed='all technical evidence. Code, dated locks and tables; prose and archive manifests outside the self-hash.',
        upstream=BASE,formal='unchanged',runner='no further experiment jobs',check='independent review before commit'),files)
def main(k):
    a.W=W;a.H=H;a.D=D;a.X=E
    a.BUNDLE=ROOT/'CombatLab25/COMBAT-FRONTIER-9-LIGHT.zip';a.inputs=inputs
    assert __debug__ and not os.getenv('F7_SPACE')
    {'inputs':inputs,'freeze':freeze,'census':a.census,'seal':lambda:a.close(True),'check':lambda:a.close(False),
     'light':lambda:a.pack(False),'pack':lambda:a.pack(True),'lint':lambda:print(len(a.small())),'staged':a.staged}[k]()
if __name__=='__main__':main(sys.argv[1])
