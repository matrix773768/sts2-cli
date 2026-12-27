from collect4 import *
STUDENTS=['B4','B8','B16','B32','B64','Only','Rand','Focus','Raw','Same']
SEEDS={'a':491031,'b':491033,'c':491039}
ARMS=['mu','G1','G3a']+[s+k for k in SEEDS for s in STUDENTS]
BUILD='v1'
def design():
    d=get('design.json')
    for f,h in d['files'].items():assert pin(HOME/f)==h,f
    assert d['design']==pin(DOC/'DESIGN.md') and d['roster']==pin(DOC/'ROSTER.csv')
    assert d['binary']==pin(executable(BUILD)) and d['pool']==pin(OUT/'pool.gz')
    return d
def lock():
    assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==BASE
    pool=get('pool.gz')
    v=[r for r in pool['rows'] if not r['compact_alias'] and not r['public_alias']]
    assert len(set(r['donor'] for r in v))==len(v)==304
    n,w=([x for x in v if x['room']==g] for g in ['Normal','Weak'])
    groups=dict(L=n[:144]+w[:32],R=n[144:224]+w[32:48],H=n[:32]+w[:6],physical=n[:64]+w[:12])
    table('ROSTER.csv',[dict(group=k,**{a:x[a] for a in ['rank','key','donor','room','enemy']}) for k,u in groups.items() for x in u])
    spec=dict(base=BASE,seeds=SEEDS,grade='XL',arms=ARMS,steps=3000,workers=8,tails=16,subtails=8,rollouts={'T':24,'TG':24},
            native='PrmGCBRF',nominee='Focusa',design=pin(DOC/'DESIGN.md'),roster=pin(DOC/'ROSTER.csv'),pool=pin(OUT/'pool.gz'),
            b8=pin(OUT/'budget/B8.json'),files={f:pin(HOME/f) for f in ['design4.py','src/search.rs','bank4.py','collect4.py',
            'allocate4.py','quality4.py','reference4.py','env4.py','bridge4.py','sources4.py','job.py','compile4.py']},
            binary=pin(executable(BUILD)),pilot={str(f.name):pin(f) for f in DOC.glob('*.csv')},time=time.time(),
            **{g:[r['rank'] for r in rows] for g,rows in groups.items()})
    print(save('design.json',spec))
if __name__=='__main__':lock()
