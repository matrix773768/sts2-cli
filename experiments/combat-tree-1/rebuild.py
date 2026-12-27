"""Read-only seeding of a new local run from sealed inputs, with no results."""
from main_tree import *
def prepare():
    src=LOG/'combat-tree-1/run01'
    assert OUT.name!='run01' and OUT.parent==src.parent and not list(OUT.iterdir())
    docs=ROOT/'docs/combat-tree-1'
    receipt=read(docs/'RECEIPT.json')
    assert digest(src/'closed.json')==receipt['manifest']
    manifest=get(src/'closed.json')
    for f,h in manifest['inputs'].items():assert digest(ROOT.parent/f)==h
    for name in ['DESIGN.md','FULL_PLAN.md','ROSTER.csv','PANEL.csv']:
        assert digest(docs/name)==manifest['docs'][name][1]
        save(DOC/name,(docs/name).read_bytes())
    files=['pool.gz','old.gz','lock.json','main.json']
    files.extend(h+'/full.exe' for h in ['v1','full1','narrow','massS','massW','massF','shareOld','shareTree','probeOld','probeTree','proof','paired'])
    files.extend('single/'+n for n in get(src/'main.json')['previous_records'])
    for name in files:
        assert digest(src/name)==manifest['private'][name][1]
        # Copy the exact frozen bytes, including already-compressed inputs.
        env1.write(OUT/name,(src/name).read_bytes())
    for sub in ['many','eval','legacy','review']:(OUT/sub).mkdir(exist_ok=True)
    print(OUT,checkplan()['tier'])
if __name__=='__main__':prepare()
