"""Move ONLY identified CE1 runtime directories into this run, preserving every byte."""
from entry1 import *
from scratch_ce1 import verify_locked
# Worker names captured before correcting the CD2 helper's scratch root.
GROUPS={
  'rp_roll1-1797603691897198900':('pilot',[
    '12172-1797603727925397300','16628-1797603728178779500','21860-1797603728166583100',
    '26784-1797603727844107900','30536-1797603728125130100','4792-1797603727925397300','844-1797603728092143500']),
  'rp_scan1-1797603876027132500':('pilot',[
    '22084-1797603906109429400','23360-1797603906060701400','28056-1797603906585520300',
    '9440-1797603906314755800','9892-1797603906340455900']),
  'rp_roll1-1797604519207637900':('main',[
    '10964-1797604550430645000','12188-1797604553179285100','13712-1797604550430645000',
    '18316-1797604553003809400','21512-1797604550430645000','4372-1797604553163213100','8296-1797604553086870700'])}
def main():
    import rp_seal12
    safe();report=verify_locked();reg=read(CD/'closed.json')['index']
    previous=load(reg);todo=[]
    for group,(phase,names) in GROUPS.items():
        job,=(Z/'tasks'/group/'jobs').glob('*.json')
        j=read(job);assert j['exit']==0 and not j['active_after'] and not j['forced']
        valid={x['seed']:x for x in pilot_data(phase)}
        for d in names:
            old=CD/'work'/d;new=Z/'work'/d
            assert old.resolve()==CD.resolve()/'work'/d and new.resolve()==Z.resolve()/'work'/d
            assert j['start']<int(d.split('-')[1])/1.e9<j['stop']
            assert all(not f.startswith('work/'+d+'/') for f in previous)
            assert old.is_dir()!=new.is_dir()
            root=old if old.is_dir() else new
            assert {p.name for p in root.iterdir()}=={'request','play-runtime'}
            assert not list((root/'play-runtime').iterdir())
            assert all(p.resolve()==root.resolve()/p.name for p in root.iterdir())
            q=read(root/'request');assert request(valid[q['seed']])[0]==q
            assert j['start']<root.stat().st_ctime<j['stop']
            todo.append((old,new,sha(root/'request'),pin(job)))
    receipts=[]
    for old,new,h,job in todo:
        if old.exists():
            assert not new.exists() and old.resolve().parent==CD.resolve()/'work' and new.resolve().parent==Z.resolve()/'work'
            old.rename(new)
        assert sha(new/'request')==h
        receipts.append(dict(new=pin(new/'request'),job=job))
    assert rp_seal12.entries(CD,('closed.json','inventory.json.gz'))==previous
    report.update(original=reg,identical=len(previous),recovered=receipts)
    emit('runtime.json',report)
    print('recovered',len(receipts),'CD2 files',len(previous))
if __name__=='__main__':main()
