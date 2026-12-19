"""Same-key diagnostic with only the hard action ceiling extended. No combat intervention."""
from common_p2 import *
import run_p2
from continue_p2 import OPEN
LONG=O/'extended'
def build():
    import od_build,legal_or
    safe()
    def edit(path):
        legal_or.exposed(path)
        assert od_build.inventory(path)==load(U/'legal/build.json')['code']
        p=path/'src/bin/collect.rs'
        x=p.read_bytes()
        assert x.count(b'if steps >= 2500 {')==1
        p.write_bytes(x.replace(b'if steps >= 2500 {',b'if steps >= 10000 {'))
    dest=LONG/'legal'
    for p in (LONG,dest):
        if not (p/'start.json').exists():put(p/'start.json',load(O/'start.json'))
    od_build.build(dest,edit)
def test():
    import live_or,repair_or
    safe()
    live_or.U=LONG
    live_or.guard=safe
    repair_or.launch('confirm')
    orig=live_or.live.nv.LAB.evaluation_world
    first=load(next((O/'debug').glob(f'{OPEN}-*.gz')))
    def inspect(*args,**kwargs):
        a=orig(*args,**kwargs)
        assert a['world']['tape'][:2500]==first['world']['tape']
        print('long run',a['status'],a['world']['steps'],a['verified'],flush=True)
        save(LONG/'result.gz',a)
        return a
    live_or.live.nv.LAB.evaluation_world=inspect
    result=live_or.play('confirm',OPEN,'P2')
    save(LONG/'settled.gz',result)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        if not (LONG/'legal/build.json').exists():build()
        test()
    else:sys.exit(run_p2.bounded('extension'))
