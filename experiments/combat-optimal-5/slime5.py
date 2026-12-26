from attainreal5 import *
import inspect
def build32():
    # preserve as many decision-independent entries as the earlier 16-limb
    # machine; the extra words are required by an extended horizon.
    src=inspect.getsource(att.build).replace('        return src\n',"""        assert src.count('_=>1750000')==1
        return src.replace('_=>1750000','_=>3300000')
""")
    ns=vars(att).copy();exec(src,ns);ns['build'](32,'att32')
def search():
    assert ram()[1]>9900000000
    att.material=lambda key:(real(int(key)),0,'nxp',['ec0'])
    k='32329'
    r=att.trial(k,7,10,618000000,3500000)
    if r and r.get('exact'):
        g=Game(real(32329));d=A/k/'7-10';m=Machine('m40b',d)
        try:q=proof5.audit(m,g,g.init,10,0,2200000,'choice.txt')
        finally:m.close()
        assert q['value']==r['lo']
        store(A/k/'confirm.json',dict(t=10,value=q,version='m40b',at=now()))
def native():
    import attaincheck5 as a
    a.DESIGN[32329]=(7,10,0)
    a.check(32329)
if __name__=='__main__':
    if sys.argv[1]=='build':build32()
    if sys.argv[1]=='go':search()
    if sys.argv[1]=='native':native()
