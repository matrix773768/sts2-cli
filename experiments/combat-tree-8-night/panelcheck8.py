"""Read-only panel contract checks after policy freeze. No policy query on these starts."""
from blind8 import *
def check():
    f=locked()
    results=[]
    for args in [['verify1.py'],['restore1.py','B201-001','--manifest-sha256',PIN]]:
        response=subprocess.check_output([sys.executable,'-B','-X','utf8',EB/args[0],*args[1:]],encoding='utf8')
        info(response.strip())
        results.append(response.strip())
    assert json.loads(results[-1])['matched']
    save('panel-check.json',dict(at=now(),manifest=PIN,policy=digest(OUT/'freeze.json'),logs=results))
def bindings():
    f=locked()
    bundle=restore1.load_locked(PIN)
    check={}
    with closing(g.Probe('g3'))as probe:
        class V:pass
        v=V();v.probe=probe
        for entry in entries():
            cell=entry['cell']
            if cell in check:continue
            r=restoration(v,bundle,entry)
            frame,=probe(**hdr(r['prefix']),init=True)
            assert frame==r['frame']
            check[cell]=dict(id=entry['id'],verified=r['public'])
            if len(check)==8:break
    assert set(check)==set(CELLS)
    info('binding',len(check),save('first-frames.json',dict(at=now(),pin=digest(OUT/'allocation.json'),records=check)))
if __name__=='__main__':{'check':check,'bindings':bindings}[sys.argv[1]]()
