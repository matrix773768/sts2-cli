"""One prospective selection, prior to fitting a primary weight."""
from data3 import *
def lock():
    guard()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==BASE
    cfg=dict(base=BASE,grade='L+',seeds=dict(a=391031,b=391033,c=391039),steps=3000,tickets=8,phases=6,workers=8,limit=14763,
        tails=16,subtails=8,width=12,cap=180,rollouts=dict(T=24,TG=24,fast=10),native='PrmGBC',audit=48,
        primary='L',replication='R',nominee='a',choice='last',binary=pin(executable(BUILD)),pool=pin(OUT/'pool.gz'),
        source=pin(PREV/'real/source.gz'),G1=verify_weight('G1'),design=pin(DOC/'DESIGN.md'),pilot=pin(OUT/'pilot/summary.json'),
        switches=pin(OUT/'sentinel.gz'),kit=pin(OUT/'kit/COMBAT-NNUE-3.md'),streams='visit3 access3 iter3 outer3 rescore3',
        files={f.relative_to(HOME).as_posix():pin(f) for f in [*HOME.glob('*.py'),*HOME.glob('src/*.rs')]})
    a=get('pool.gz')['rows']
    def roster(room):return [r for r in a if r['room']==room and not r['compact_alias'] and not r['public_alias']]
    n,w=roster('Normal'),roster('Weak')
    assert len(n)>=144 and len(w)>=32
    ids=lambda rows:[x['rank'] for x in rows]
    cfg.update(L=ids(n[:96]+w[:20]),R=ids(n[96:144]+w[20:32]),H=ids(n[:24]+w[:4]),physical=ids(n[:32]+w[:6]))
    log=[]
    for r in a:
        i=r['rank']
        if i in cfg['L']+cfg['R']:
            log.append(dict(group='L' if i in cfg['L'] else 'R',rank=i,donor=r['donor'],room=r['room'],enemy=r['enemy'],
                 field=int(i in cfg['H']),native=int(i in cfg['physical']),conditions=16))
    assert len(log)==len({r['donor'] for r in log})==176
    table('ROSTER.csv',log)
    cfg.update(roster=pin(DOC/'ROSTER.csv'),created=time.time())
    print('design',save('design.json',cfg))
if __name__=='__main__':lock()
