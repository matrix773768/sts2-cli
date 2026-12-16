"""Primary readout is always the first N8, with an independent repeat as a separate check."""
from rp_join8 import *
TRAIN_CONFIG=DES/'training.json'

def make_blind():
    p=read(PLAN)
    tasks={}
    def add(t):
        tasks.setdefault(t['g'],[]).append(t)
    for role in ('held','late'):
        for i,s in enumerate(p['order'][role]):
            for u in library(s).values():
                if u['kind']!='one':continue
                for e in enemies(u,'r8-'+role):
                    if role=='late':
                        add(block(u,e,'late',8,'N'))
                    else:
                        add(block(u,e,'confirm',8,'N'))
                        if i<12:
                            add(block(u,e,'cal',8,'H'))
                        add(block(u,e,'repeat',8,'N'))
    # All pairs, targets never selected by their performance. One enemy for each table.
    for role in ('train','held'):
        options=[]
        for s in p['order'].get(role,p['old'].get(role)):
            both=[u for u in library(s).values() if u['kind']=='multi']
            if both:
                options.append(min(both,key=lambda u:sig(['combo-act',u['id']])))
        for j,u in enumerate(sorted(options,key=lambda u:sig(['combo',u['id']]))[:6]):
            e=enemies(u,'r8-pair')[j%2]
            add(block(u,e,'pair_'+role,8,'N',moves=[list(x) for x in itertools.product(range(4),repeat=2)]))
    return tasks

def freeze():
    gate(500000000)
    assert not LOCK.exists()
    tasks=make_blind()
    p=read(PLAN)
    a=fast(PACK)
    for t in tasks['confirm']+tasks['late']:
        assert t['seed'] in p['order']['held']+p['order']['late']
    assert not {t['seed'] for t in tasks['confirm']+tasks['late']}&{t['seed'] for v in a['units'].values() for t in v}
    assert not any((DATA/g).exists() for g in tasks)
    rules=dict(seed=81026,draw=81351,steps=2048,check=128,batch=128,lr=.00035,wd=.01,clip=2.,
        scale='max(20,RMS on the selected training fold); constant for fit',ratio=.01,
        stream='one shuffled pass to ensure coverage, then world-uniform, row-uniform within world',
        criterion='lowest dev N per-world selected mean loss on singles, earliest step wins ties. First index on task ties.',
        truncated='If time limited: whole prefixed training blocks in locked order, no replacement. Reserve confirm before repeats.',
        primary='first confirm only, world > eligible act > menu > encounter. No mixing with late, repeat, pilot, or development.',
        calibration='first twelve held worlds, H8 split into halves',
        combos='up to six worlds each domain, split N8 halves, all 3x3 interactions. No combination data added to fit.',
        funding='confirm, late, cal, repeat, pairs conditional on time; partial repeats diagnostic only')
    print({g:(len(v),len(set(t["seed"] for t in v)),sum(len(t["moves"])*t["n"] for t in v)) for g,v in tasks.items()})
    print(put5(TEST,dict(frozen=now().isoformat(),plan=pin(PLAN),panel=pin(PACK),units=tasks,rules=rules)))

if __name__=='__main__':
    freeze()
