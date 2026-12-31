"""Local deliverable. No protected panels or internal engine states."""
from resume import *
import read_pairs
def pack(n):
    safe()
    assert n==32+int(next(iter(rows(DOC/'VERIFIED-LATER.csv')))['prefix'])
    contents={}
    def add(p,base=DOC):
        assert p.is_file() and not p.is_symlink()
        name=p.relative_to(base).as_posix()
        assert name not in contents
        contents[name]=p.read_bytes()
    for pattern in ['MATCH-*.csv',f'MATCH{n}-*.csv','AMPLITUDE*.csv','UNSCORED*.csv','VARIANCE-STATUS.csv',
                    'WITNESS-WORK.csv','VERIFIED-SAME.csv','VERIFIED-LATER.csv','DATA.md','PAIR-EXTEND.md','CONTROL.md',
                    'BRIDGE-32-*.csv',f'BRIDGE-{n}-*.csv']:
        entries=sorted(DOC.glob(pattern))
        assert entries,pattern
        for p in entries:add(p)
    add(X/'read_pairs.py',X)
    for key in (f'MATCH{n}-MANIFEST','MATCH-MANIFEST','AMPLITUDE-MANIFEST','UNSCORED-MANIFEST'):
        ledger=list(rows(DOC/(key+'.csv')))
        assert len(ledger)==47
        for z in ledger:
            p=W/z['file']
            assert digest(p)==z['sha']and p.parent==W/'paired'
            add(p,W)
    contents['COLUMNS']=f'{n}\n'.encode()
    contents['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+k+'\n'for k,b in contents.items()).encode()
    destination=R.parent/'CombatLab25/FRONTIER-2B-PAIRED-DEV.zip'
    tmp=W/'paired-check.zip'
    if not tmp.exists():
        with zipfile.ZipFile(tmp,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as file:
            for k,b in contents.items():file.writestr(k,b)
    with zipfile.ZipFile(tmp)as f:
        assert sorted(f.namelist())==sorted(contents)
        assert all(f.read(k)==raw for k,raw in contents.items())
    read_pairs.validate(tmp)
    if not destination.exists():
        with destination.open('xb')as out:out.write(tmp.read_bytes())
    assert digest(destination)==digest(tmp)
    side=destination.with_suffix('.sha256')
    if not side.exists():
        with side.open('x',encoding='ascii',newline='')as f:f.write(digest(destination)+'  '+destination.name+'\n')
    assert side.read_text().split()[0]==digest(destination)
    dump(DOC/'PAIR-PACK.json',dict(path=destination.relative_to(R.parent).as_posix(),sha256=digest(destination),
         size=destination.stat().st_size,items=len(contents),prefix=n,utc=now()))
    print('pair pack',digest(destination),destination.stat().st_size,len(contents))
if __name__=='__main__':pack(int(sys.argv[1]))
