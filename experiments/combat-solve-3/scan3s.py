from ctx3s import *
from extend_ss import Extended,add_codes,classify
from survey_ss import auth,openings,allow
from drive_ss import Dual,actual,Host,check
import math5,wide1,access
def baseline():
    auth()
    assert hashfile(access.RECEIPT)==read(Zss/'plan.json')['panel']
    for name,h in read(Zss/'lock.json')['dependencies'].items():assert hashfile(W/name)==h,name
    assert hashfile(Zss/'menu.gz')==read(Dss/'REVIEW.json')['evidence']['menu.gz']
    add_codes()
def features(c):
    return {k:v for k,v in c.items()if k in ('kind','level','damage','block','target','base_cost','cost','affliction','enchantments','replay','keywords','cost_modifiers','card_type','variables')}
def explain(f,r):
    out=set();b=f['board'];kinds={c['kind']for c in f['deck']}
    for c in f['deck']:
        k=c['kind']
        if k not in math5.KINDS:out.add('dictionary.'+k)
        if c['level']not in (0,1):out.add('level.'+k)
        if c['enchantments']and not wide1.sown(c):out.add('modifier.'+k+'.'+c['enchantments'][0][0])
        if c['cost_modifiers']or c['affliction']!='None'or c['keywords']!='None'or c['replay']:out.add('instance.'+k)
        try:math5.val(wide1.base(c))
        except wide1.EXCEPTIONS:out.add('tag.'+k)
    for p in b['potions']:
        if p not in math5.POT_CODE:out.add('unknown-potion.'+p)
    if len(b['potions'])>1 and tuple(b['potions'])not in wide1.old.PAIRS:out.add('belt.'+'+'.join(b['potions']))
    if math5.ids(b)not in math5.FOES:out.add('roster.'+'+'.join(math5.ids(b)))
    if set(kinds)&{'RageCard','NeowsFury','Headbutt','StampedeCard','ExpectAFight','FightMe','SwordBoomerang','DarkEmbraceCard','Pyre'}:
        out.update('event.'+k for k in kinds&{'RageCard','NeowsFury','Headbutt','StampedeCard','ExpectAFight','FightMe','SwordBoomerang','DarkEmbraceCard','Pyre'})
    try:
        g=Extended(f)
        check.project(g,g.init,b);check.menu(g,f)
    except wide1.EXCEPTIONS as e:
        t=traceback.extract_tb(e.__traceback__)[-1]
        key=str(e)[:90] if isinstance(e,KeyError)else ''
        out.add(f'failure.{Path(t.filename).stem}.{t.name}.{t.lineno}.'+key)
    return sorted(out)
def run():
    print(gate());baseline()
    used={r['donor']for r in read(Zss/'set-ABC.gz')}
    root=read(Zss/'map-ABC.gz');seen=Counter();hist=Counter();variants={};evidence=[]
    u=Dual('final')
    try:
        for (part,j,x),r in zip(openings(),root,strict=True):
            f=x['f'];b=f['board'];k=r['entry']
            assert k==x['r']['entry_key']and sha(raw(f))==r['public'] and part==r['part']
            assert classify(f)==(r['remaining'],r['checked'],r['added'])
            if not r['remaining']:check.compare(Extended(f),Extended(f).init,u,f)
            causes=explain(f,r)
            failures=[s for s in causes if s.startswith('failure.')]
            if not r['checked']:hist.update((r['room'],s)for s in failures)
            vs=[]
            for c in f['deck']:
                obj=features(c);h=sha(raw(obj));vs.append(h)
                v=variants.setdefault(h,dict(card=obj,Weak=0,Normal=0))
                v[r['room']]+=1
            seen[r['room'],bool(r['remaining']),r['checked'],bool(failures)]+=1
            evidence.append(dict(rank=r['rank'],used=r['donor']in used,variants=vs,causes=causes,roster=math5.ids(b)))
    finally:u.close()
    print(seen,hist.most_common(24),len(variants))
    put3s('scan.gz',dict(evidence=evidence,variants=variants))
    for room in ['Normal','Weak']:
        groups=Counter()
        for r,s in zip(root,evidence):
            if room!=r['room']:continue
            other=set(t for t in r['remaining']if not t.startswith(('binding.','joint.card.','card.')))
            if not other and not r['checked']:groups.update([tuple(t for t in r['remaining']if t.startswith('card.'))])
        print(room,groups.most_common(20))
if __name__=='__main__':run()
