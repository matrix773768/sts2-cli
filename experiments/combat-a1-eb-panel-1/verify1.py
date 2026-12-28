"""Read-only seal and CSV verification. Does not replay any battle or require a particular HEAD."""
from siteeb import *
import ebscore
from pathlib import PurePosixPath
def listing(directory,omit=()):
    files={}
    for f in sorted(directory.rglob('*')):
        name=f.relative_to(directory).as_posix()
        if name in omit or '__pycache__'in f.parts:continue
        if f.is_file():
            assert f.resolve()==f and not f.name.startswith('.eb-')
            files[name]=[f.stat().st_size,digest(f)]
    return files
def sidecars():
    folder=OUT.parent
    return {f.relative_to(folder).as_posix():[f.stat().st_size,digest(f)]
        for f in sorted([folder/'reserved.json',folder/'disposition.json',*(folder/'jobs').glob('*.json'),*(folder/'prep').glob('*.json')])}
def verify_inputs():
    kit()
    pub=read(DOC/'PANEL.json')
    assert pub['base']==BASE and pub['kit_sha256sums']==KITPIN and pub['branch']==BRANCH
    for name,key in [('registry.json','registry'),('manifest.json','manifest'),('P.csv','P'),('P-summary.json','P_summary'),
                     ('audit.json','audit'),('regression.json','historical')]:
        assert pub[key]==digest(OUT/name),name
    m=get('manifest.json');a=get('audit.json');reg=get('registry.json')
    assert m['registry']==a['registry']==pub['registry']and pub['manifest']==a['roster']
    assert m['quota']==pub['quota']and len(m['rows'])==a['rows']==pub['full']==pub['cold']==12*m['quota']
    assert pub['roster']==a['scan']and pub['freshness']==a['identity']and pub['differences']==pub['unresolved']==0
    assert reg['git']==BASE and reg['kit']==KITPIN and reg['panel1']['sources']['config']==pub['inputs']['settings']
    for arg in ('native','observer'):
        blob=reg['panel1']['sources'][arg]
        assert digest(LOG.parent/blob['path'])==blob['sha256']==pub['inputs']['h2'if arg=='native'else'g3']
    for arg in ('weights',):
        for rel,h in pub['inputs']['assets'][arg].items():
            assert digest(LOG.parent/rel)==h,rel
    for nm,h in reg['panel1']['sources']['host'].items():
        assert digest(ROOT/nm)==h,nm
    assert digest(ROOT/'experiments/combat-solve-8/clocks8.py')==pub['inputs']['clocks']
    assert digest(native.TREE/'closed.json')==native.T2
    assert digest(LOG/'combat-nnue-5/run01/native-registry.gz')==native.NN5
    for book,k in [(reg['panel1'],'code'),(get('pilot.json'),'pins'),(get('freeze.json'),'code'),(get('reference.json'),'pins'),
                   (get('cold.json'),'pins'),(a,'pins')]:codes(book[k])
    assert digest(OUT.parent/'reserved.json')==get('freeze.json')['reserved']
    assert read(OUT.parent/'reserved.json')['worlds']==reg['plan']
    assert digest(OUT.parent/'disposition.json')==get('freeze.json')['disposition']
    assert len(m['donor_files'])==m['donors_scanned']
    for i,sig in enumerate(m['donor_files']):assert digest(native.donor_file(i))==sig
    rows=table(OUT/'P.csv')
    assert ebscore.summary(ebscore.bind(rows,m,pub['manifest']))==get('P-summary.json')
    expected=get('reference.json')['files']
    for row in rows:assert expected[row['slot']]==digest(native.baseline_file(row['slot']))==row['receipt']
    assert len(rows)==len(expected)==len(list((OUT/'reference').glob('*.gz')))
    assert len(table(DOC/'REGRESSION.csv'))==189
    assert len(table(DOC/'ROSTER.csv'))==len(table(DOC/'CONDITIONS.csv'))==12
    for r in table(DOC/'BASELINE.csv'):
        group=get('P-summary.json')['groups'][r['group']]
        assert int(r['wins'])==group['wins']and int(r['n'])==group['n']
    return pub
def verify():
    receipt=read(DOC/'SEAL.json')
    assert digest(OUT/'closed.json')==receipt['closed_sha256']
    closed=get('closed.json')
    assert closed['private']==listing(OUT,('closed.json',)) and closed['sidecars']==sidecars()
    assert closed['docs']==listing(DOC,('SEAL.json',))and closed['code']==listing(HERE)
    pub=verify_inputs()
    assert receipt['manifest']==pub['manifest'] and receipt['audit']==pub['audit']
    print('Verified',pub['full'],'slots',pub['roster']['distinct'],'masters',len(closed['private']),'private files',receipt['closed_sha256'])
if __name__=='__main__':verify()
