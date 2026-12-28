"""Check the original supplied kit. --create only initializes a new empty run."""
from env3 import *
import zipfile
HASH='71a482cdf3017a467496657e4edf681d72aa6ed295157d84607b5631e4daeaa9'
def prepare(f,create):
    assert digest(f)==HASH
    data={}
    with zipfile.ZipFile(f)as z:
        assert z.testzip()is None
        for p in z.infolist():
            if p.is_dir():continue
            n=Path(p.filename).name
            assert p.filename=='COMBAT-TREE-3/'+n and n not in data
            data[n]=z.read(p)
    for line in data['SHA256SUMS'].decode().splitlines():
        h,n=line.split()
        assert sha(data[n])==h
    if create:
        assert OUT.name!='run01' and not OUT.exists()
        guard()
        save('start.json',dict(time=now(),free=watch(),kit=HASH,base=BASE,branch='research/m1-rep-9d2a',reproduction=True))
        for n,v in data.items():save(KIT/n,v)
    for n,v in data.items():assert (KIT/n).read_bytes()==v
    print(pins()['weights'])
    print(OUT)
if __name__=='__main__':prepare(Path(sys.argv[1]),sys.argv[2:]==['--create'])
