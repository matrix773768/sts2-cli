"""Split once before generating alternatives. Historical trajectories act as field recordings."""
from domain6 import *
from rp_pool5 import put5
from rp_features3 import public
from pathlib import Path
import csv,math

DES=JOB/'design'
SPLIT=DES/'worlds.json'
CASE=1926197246
NATIVE='fixed-glory-1'
BOSSES=('AEONGLASS_BOSS','QUEEN_BOSS','TEST_SUBJECT_BOSS')

def csv5(name):
    p=FIVE/'results'/name
    assert sha(p)==read(FIVE/'results/manifest.json')[name]
    return list(csv.DictReader(p.read_text('utf-8-sig').splitlines()))

def order(tag,values):
    return sorted(values,key=lambda s:sig(['rp6/v1',tag,s]))

def split():
    legacy=order('split',[int(r['seed']) for r in csv5('population.csv')
        if int(r['entrances']) and int(r['seed'])!=CASE])
    recent=order('hold',[int(r['seed']) for r in csv5('fresh/search.csv') if int(r['entrances'])])
    roles=dict(engineering=[CASE],dev=legacy[:4],train=legacy[4:],held=recent)
    assert len(set(sum(roles.values(),[])))==36
    for k,v in roles.items():
        print(k,v)
    put5(SPLIT,dict(roles=roles,base=HEAD,old=pin(FIFTH/'population/index.json'),
        source='H first-boss archive. Hash order within seed, take first eligible contiguous last four. No outcome ranking.',
        scope='One source per world. RP5 supplement reserved for held. Any earlier H observations are historical.',
        exclusions='No entrance, non-ordinary source, complex menu, altered resources, failed adjacent tests.',
        rule='all registered train/dev/held if possible; no replacements across groups'))

def donors(seed,role):
    if role=='held':
        c=read(FIFTH/f'study/supplement/H/{seed}/complete.json')
        assert c['policy']=='O96-SF8' and c['seed']==seed
        for ref in order('receipt',c['receipts']):
            t=read(open_pin(ref))
            if t['inside'] and t['marks'] and t['status'] in ('Death','Victory'):
                yield t
    else:
        ind=read(open_pin(read(SPLIT)['old']))
        t=read(open_pin(next(v for v in ind['parts'] if v['path'].endswith(f'/{seed}.json.gz'))))
        for i in order('source',list(range(len(t['rows'])))):
            yield t['rows'][i]

def recover(ref):
    x=read(open_pin(ref))
    x=x.get('record',x)
    assert x['verified'] and x['identity']=='O96-SF8'
    return x

def draft(t,role):
    d=recover(t['file'])
    seed=t['seed']
    assert d['seed']==seed and t['arm']=='H'
    w=d['world']
    rows=w['rows']
    cut=t['marks'][0]['step']-1
    fights={v['floor']:v for v in w['ov_fights'] if v['step']<cut and v['room'] in ('Weak','Normal','Elite')}
    menu=[r for r in rows if r['ov_pre']['act']==3 and r['step']<cut and
          r['ov_pre']['phase']=='CardReward' and r['ov_pre']['floor'] in fights]
    if len(menu)<4:
        return None,'short-'+str(len(menu))
    chosen=menu[-4:]
    if len({r['ov_pre']['floor'] for r in chosen})<4:
        return None,'multiple-same-floor'
    seq=[]
    for r in chosen:
        st=r['ov_pre']
        f=fights[st['floor']]
        if not f['step']<r['step'] or r['mask'] is not None or r['ov']['kind']!='card':
            return None,'masked-or-special'
        offers=r['offers']
        n=len(offers['cards'])
        if n!=3 or offers['bundles'] or r['menu']!=[f'PickCardReward {{ idx: Some({i}) }}' for i in range(n)]+['PickCardReward { idx: None }']:
            return None,'nonstandard'
        if len(r['ov']['candidates'])!=4 or r['action']!=w['tape'][r['step']]:
            return None,'incomplete-choices'
        seq.append(dict(step=r['step'],floor=st['floor'],room=f['room'],enemy=f['enc'],offers=offers['cards'],
            ench=offers['enchant'],history=r['action'],old_base=r['base'],skip=n))
    base=chosen[0]['ov_pre']
    if {'BingBong','BookOfFiveRings','LuckyFysh','PaelsWing'} & {a for a,*_ in base['relics']}:
        return None,'complex-add'
    begin=seq[0]['step']
    return dict(seed=seed,role=role,attempt=t['index'],ref=t['file'],start=base,menus=seq,
        tape=w['tape'][:seq[-1]['step']],public=public(base,rows,begin),regression=bool((t.get('lineage') or {}).get('regress')),
        first_step=cut,legal=math.prod(m['skip']+1 for m in seq)),None

def parts(role,seed):
    for i,t in enumerate(donors(seed,role)):
        if i>=32:
            break
        u,reason=draft(t,role)
        yield t['index'],u,reason

def record():
    for role,seeds in read(SPLIT)['roles'].items():
        for seed in seeds:
            dest=DES/f'pool/{seed}.json.gz'
            if dest.exists():
                continue
            skipped=[]
            for idx,u,reason in parts(role,seed):
                if not reason:
                    break
                skipped.append([idx,reason])
            else:
                u=None
            print(seed,role,None if not u else (idx,[m['floor'] for m in u['menus']]),len(skipped),flush=True)
            put5(dest,dict(seed=seed,role=role,problem=u,skipped=skipped))

def query(u,picks,enemy,k,tag,adjacent=False):
    from rp_chain import stream
    key,actor=stream('rp6/'+tag+'/'+enemy,u['seed'],k)
    assert enemy in BOSSES and key!=actor and actor!=u['seed']
    assert 0<len(picks)<=len(u['menus'])
    seq=u['menus'][:len(picks)]
    t=u['tape']
    last=seq[0]['step']
    items=[]
    for m,i in zip(seq,picks,strict=True):
        assert type(i) is int and 0<=i<=m['skip']
        items.append(dict(step=m['step'],gap=t[last:m['step']],pick=i))
        last=m['step']
    return dict(act2_standard=True,rp_glory=True,rp5_single=True,rp5_no_manual=True,
        prefix=t[:seq[0]['step']],enc=enemy,hp='full',key=key,
        rp6=dict(domain=NATIVE,adjacent=adjacent,items=items)),actor

if __name__=='__main__':
    gate()
    if not SPLIT.exists():
        split()
    record()
