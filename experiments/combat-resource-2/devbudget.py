"""Pre-appointed development roots. T originals, disabled copy, silent scan."""
from budgetport import *
from collections import defaultdict
DEFAULT=dict(mode='panel',nodes=80,probes=10,confirm=8)
def development():
    t=get('roles.json')['groups']['dev']
    by=defaultdict(list)
    for k in sorted(t,key=lambda k:sha(('budget2-0'+k).encode())):by[t[k]['cell']].append(t[k])
    cells=['1Elite','2Boss','1Boss','2Elite','2Normal','1Elite','1Boss','2Boss','2Normal','1Elite','1Normal','1Weak']
    cells+=['1Elite','1Boss','2Boss']*6+['2Elite','2Normal','1Boss','2Normal','1Elite','2Normal']
    rows=[by[k].pop()for k in cells]
    assert len(rows)==36==len({x['id']for x in rows})
    if not (OUT/'visible.json').exists():return rows
    # Preserve the entire initial cohort. Enrich the next 24 by deck alone.
    seen={r['id'] for r in rows[:12]}
    active={'PommelStrike','ShrugItOff','Offering','BattleTrance','Dropkick'}
    extra=sorted((v for v in get('visible.json')if v['r']['id']not in seen),
        key=lambda v:(-bool(active.intersection(v['cards'])),v['r']['cell'].endswith('Weak'),
            sha(('dev-budget'+v['r']['id']).encode())))
    return rows[:12]+[v['r']for v in extra[:24]]
def ticket(r,k,label):
    return int(sha(orjson.dumps(['RES2-FRESH',label,r['id'],k]))[:15],16)+2**60
def front(y):
    z=y['result']
    return next((x[4]for x in z.get('log',[])if x[0]==0),{})
def note(y):return front(y).get('resource',{})
def package(y):return note(y).get('discovery',{}).get('package')
def strip(y):
    return [(j,t,k,n,{key:x for key,x in row.items()if key!='resource'})for j,t,k,n,row in y['result'].get('log',[])]
def equivalent(y,z):
    assert all(y['result'][k]==z['result'][k]for k in ('tape','won','settled','backend','drink','fees'))
    assert strip(y)==strip(z)
def pilot(tag,n,lane,total):
    with closing(Connection('confirm1'))as ref,closing(Connection(tag))as fork:
        for i,r in enumerate(development()[:int(n)]):
            if i%int(total)!=int(lane):continue
            file=f"pilot/{tag}/{r['id']}.gz"
            if (OUT/file).exists():continue
            runs={}
            for m in (['T','off','panel']if i%2 else ['panel','off','T']):
                h=ref if m=='T'else fork
                x=h.run(r,dict(rule=DEFAULT)if m=='panel'else{})
                runs[m]=x
                info(r['id'],m,round(x['ns']/1e6),x['result']['settled'],note(x).get('state'),front(x).get('skip'))
            for m in ['off','panel']:equivalent(runs['T'],runs[m])
            save(file,orjson.dumps(dict(r=r,runs=runs)))

def trials(y):
    return [x[4]['resource']for x in y['result'].get('log',[])if x[4].get('resource',{}).get('phase')=='trial']
def pairs(y):
    return [t for t in trials(y)if t['methods']]
def pilotdata(tag):
    for r in development():
        key=f"pilot/{tag}/{r['id']}.gz"
        if (OUT/key).exists():yield r,get(key)['runs']['panel']
def show(tag):
    for r,y in pilotdata(tag):
        print(r['id'],len(trials(y)),len(pairs(y)),[(t['at'],t['source'],t['anchor'],[m+str(p['j'])+('+'if p['quote']['ok']else'')for m,p in t['methods'].items()])for t in pairs(y)][:3])
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='child':globals()[args[0]](*args[1:])
    else:lanes(int(args.pop()),'child',op,*args)
