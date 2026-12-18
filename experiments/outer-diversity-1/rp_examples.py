"""Exercise exact prefixes and the ambiguity gate. Keep the unmodified handoff out of Git."""
from sample import *
import zipfile
def main_tests():
    safe()
    handoff=REPO.parent/'outer-diversity-1-handoff-63e9a33'
    original=REPO.parents[3]/'Downloads/OUTER-DIVERSITY-1-handoff.zip'
    z=Z/'reference.zip'
    if not z.exists():
        assert sha(original)==read(Z/'start.json')['zip']
        atomic(z,original.read_bytes())
    assert sha(z)==read(Z/'start.json')['zip']
    with zipfile.ZipFile(z) as f:
        n={}
        for filename in ('SHA256SUMS','HANDOFF-SHA256SUMS'):
            items=f.read(filename).decode().splitlines();n[filename]=len(items)
            assert (D/filename).read_bytes()==f.read(filename)
            for line in items:
                h,name=line.split(None,1);assert sha(handoff/name)==h==hashlib.sha256(f.read(name)).hexdigest()
        assert DESIGN.read_bytes().startswith(f.read('STS2-EXPERIENCE-FRAMEWORK.md').replace(b'  \n',b'\n').rstrip())
        assert f.read('START-HERE.md')==(D/'START-HERE.md').read_bytes()
        assert f.read(SPEC.name)==SPEC.read_bytes()
    ix=read(Z/'index.json');r=Independent();rules=read(Z/'bank.json')['rules']
    pool=load(ix['groups']);summ=[];examples=[]
    def probe(args,expect=None):
        opt=parser().parse_args(args.split());n,sel=select(arr,ix,rules,opt)
        if expect!=None:assert n==expect,(args,n,expect)
        summ.append(dict(args=args,matches=n))
        print(args,n,flush=True)
        for pos in sel:
            i,j=divmod(pos,4);g=load(pool['parts'][i//512])['rows'][i%512]
            out=restore(r,g,j,opt.floor,opt.native,True)
            assert len(out['deck'])==arr['n'][pos,opt.floor]
            assert sum(v[3] for v in out['deck'])==arr['level'][pos,opt.floor]
            if opt.donor:assert opt.donor in out['donors']
            if opt.pair:assert set(opt.pair)<={v[2] for v in out['deck']}
            if opt.native:assert out['synthetic_fixture']['act']==opt.act
            examples.append(out)
        return n
    with np.load(open_pin(ix['components'])) as arr:
        probe('--act 2 --floor 30 --native',65430)
        probe('--act 1 --floor 15 --pool all --group 2950 --arm open --native',1)
        probe('--act 2 --floor 30 --pool all --group 2950',0)
        probe('--act 2 --floor 30 --pool all --group 2950 --include-uncertain --native',0)
        probe('--act 2 --floor 30 --group 14644 --pool all --arm open --native',1)
        assert probe('--act 2 --floor 30 --mechanism exhaust --pair BurningPact DarkEmbraceCard --native')>0
        assert probe('--act 1 --floor 7 --size 13 20 --up 0 4 --smith 0 1 --arm plain --pool all')>0
        d=examples[-1]['donors'][0]
        assert probe('--act 1 --floor 7 --donor '+d)>0
        assert probe('--act 2 --floor 30 --card Anger --pool all --arm persistent')>0
        try:probe('--act 1 --floor 16 --native')
        except ValueError as e:assert 'pre-boss' in str(e)
        else:raise AssertionError('stale future deck allowed')
    table('examples.csv',summ);emit('examples.json.gz',examples)
    emit('handoff.json',dict(counts=n,zip=pin(z),design_original=sha(handoff/'STS2-EXPERIENCE-FRAMEWORK.md'),
                             design_with_links=sha(DESIGN),official=sha(POLICY),archived_prototype=True))
if __name__=='__main__':main_tests()
