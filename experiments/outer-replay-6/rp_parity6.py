"""Preserve the original fit code before consolidating public functions and check the result."""
from domain6 import *
from rp_pool5 import put5

NOTE=JOB/'design/fit-code.json.gz'
FILES=('rp_value6.py','rp_learn6.py')
def preserve():
    rows={k:dict(sha=sha(HERE/k),source=(HERE/k).read_text('utf8')) for k in FILES}
    assert rows['rp_learn6.py']['sha']==read(JOB/'models/frozen.json.gz')['code']
    print(put5(NOTE,rows))

def compare():
    import ast,public6
    import rp_value6 as v,rp_learn6 as q
    before=read(NOTE)
    def definitions(s):
        return {x.name:ast.dump(x) for x in ast.parse(s).body if isinstance(x,(ast.FunctionDef,ast.ClassDef))}
    shared=definitions((HERE/'public6.py').read_text('utf8'))
    for k in FILES:
        prior=definitions(before[k]['source'])
        now_defs=definitions((HERE/k).read_text('utf8'))
        assert all(now_defs.get(t,shared.get(t))==x for t,x in prior.items())
    assert v.Value is public6.Value and q.ranker is public6.ranker
    import refit6
    refit6.run()
    print('shared implementation unchanged',sha(NOTE))

if __name__=='__main__':
    preserve() if sys.argv[1]=='save' else compare()
