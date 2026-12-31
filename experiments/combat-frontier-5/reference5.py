"""Only the offline reference process can instantiate Verify.original."""
from hub5 import *
def launch(label):
    guard(True);setup();start=time.monotonic()
    with closing(pv.Verify())as p:
        assert p.cfg==PC
        for r in pilot():
            entry=prefix(r,p.probe)
            a=p.original(entry)
            print(r['id'],a['settled'],a['steps'],round(time.monotonic()-start,1),flush=True)
            record(W/label/(r['id']+'.gz'),dict(case=r,b=entry['prefix'],result=p.test,receipt=a))
        lab=p.c.lab
        print(lab.live.__file__,lab.ww.__file__,p.c.poentry.__file__,p.dir,flush=True)
        print(type(p.lab),p.lab.run.__module__,p.lab.__class__.__module__,str(p.lab.lanes.keys())[:400],flush=True)
        record(HOST/(label+'.json'),dict(host=p.dir.relative_to(HOST).as_posix(),loaded=lab.proc_events,modules={
            k:str(getattr(v,'__file__',''))for k,v in sys.modules.items()if str(R)in str(getattr(v,'__file__',''))}))
if __name__=='__main__':launch(sys.argv[1])
