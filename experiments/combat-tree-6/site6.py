"""Absolute historical inputs. Everything new is confined to a new slot."""
from pathlib import Path
import os,sys
T5=Path(__file__).resolve().parent.parent/'combat-tree-5'
sys.path.insert(1,str(T5))
import site5 as five,play5 as prior
from site5 import *
R5=five.OUT
HOME=Path(__file__).resolve().parent
OUT=LOG/'combat-tree-6'/os.environ.get('TREE6_RUN','run01')
assert OUT.resolve().parent==LOG/'combat-tree-6' and __debug__ and R5.name=='run01'
DOC=ROOT/'docs/combat-tree-6'if OUT.name=='run01'else OUT/'tables'
env5.OUT=OUT;env5.DOC=DOC
BASE='866836900802b816e7ddcb0a8fc2b9612e7ea8f9'
FIVE='b3be26fd5be1dd1c891fae6facad7523d43a29455d43615a09d2f1219e17cfe4'
Q=prior.Q;INF=prior.INF
def prev(n):return get(R5/n)
def pins():
    five.pins()
    assert digest(R5/'closed.json')==FIVE and sha(raw(prev('closed.json')['code']))==prev('closed.json')['receipt']['code_sha']
    for n,(sz,h)in prev('closed.json')['code'].items():assert digest(T5/n)==h
    assert digest(R5/'build/proto/serve.rs')==prev('build/proto/meta.json')['src']
    assert digest(R5/'build/proto/serve.exe')==prev('build/proto/meta.json')['sha']
def start():
    guard();pins()
    assert subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()==BASE
    roles=ro('roles.json');p=PREV/'real/source.gz'
    assert roles['origin']==digest(p)==get(B/'origin.json')['data']
    assert digest(B/'val5/plan.gz')==get(B/'closed.json')['private']['val5/plan.gz'][1]
    x=get(p)['rows']
    old={x[i]['master']for u in get(B/'val5/plan.gz')['parts']for i in u}
    assert len(old)==roles['old5']
    blocked={r['master']for g in get(H/'roster.gz')['data'].values()for r in g}
    assert len(blocked)==136
    slots=ro('design.json')['input']
    for g in ('pilot','dev','diag','test','weak','native'):
        assert slots[g]==digest(R4/f'groups/{g}.gz')
    test=group('test')
    focus={int(f['pos'])//4 for f in csv.DictReader((ROOT/'docs/combat-tree-5/DECOMPOSE.csv').read_text().splitlines())}
    focus|={231//4,478//4,392//4,53//4,126//4,72//4,313//4}
    diag={test[i]['master']for i in focus}
    # Pilot on the exact 24 rows earmarked as engineering pilot in TREE-4.
    # Keep all TREE-5 focused cases and all TREE-6 diagnostics outside transfer.
    used=blocked|old|diag|{r['master']for g in ('pilot','native')for r in group(g)}|{group('dev')[i]['master']for i in (4,8,9)}
    historical={r['master']for r in test}
    candidates=[r for r in x if r['split']==1 and r['room']=='Normal' and r['master']not in used]
    fresh={r['master']for r in candidates}-historical
    selected=[]
    for r in sorted(candidates,key=lambda r:(r['master']in historical,number('tree6-world-v1',r['entry']))):
        if r['master']in used:continue
        assert not r['state'][124]and len(r['state'])==387
        used.add(r['master']);selected.append(r)
        if len(selected)==128:break
    assert len(selected)==128
    meta=dict(at=now(),began='2026-12-28T16:43:12+08:00',base=BASE,branch='research/m1-rep-9d2a',tree5=FIVE,
        free=watch(),origin=roles,blocked=sorted(focus),weights=prev('start.json')['weights'],lib=digest(LIB),
        pool=len(set(r['master']for r in candidates)),new=len(fresh),overlap=sum(r['master']in historical for r in selected),
        worlds=save('pool.gz',selected),native=slots['native'],pilot=slots['pilot'],dev=slots['dev'],diag=slots['diag'],
        license='historical split 1 only. No old validation or targeted case masters. Real group exactly TREE5 historical transfer/review. No promotion.')
    print(meta['pool'],meta['new'],meta['overlap'],meta['free'],len(focus));print(save('start.json',meta))
if __name__=='__main__':start()
