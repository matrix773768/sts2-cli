"""Dispatch names separate sampling, search and future combat streams."""
from bank import *
import zlib
def binary(name):
    if name=='preflight':return open_pin(read(B/'ready-rep22_act2_1.json')['bins'][name])
    return open_pin(read(B/'active.json')['binaries'][name])
class ActivePipe(Pipe):
    def __init__(self,name):
        self.p=subprocess.Popen([str(binary(name))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        Finalize(None,self.close,exitpriority=22)
@lru_cache(maxsize=1)
def base():return read(Z/'base.json')
@lru_cache(maxsize=1)
def envs():return load(base()['pool'])
@lru_cache(maxsize=1)
def groups():return load(base()['source'])['rows']
@lru_cache(maxsize=1)
def offsets():return read(Z/'offset.json')['parts']
@lru_cache(maxsize=24)
def record(j,i):
    ref,index=offsets()[j];start,n,h=index[i]
    with (ASSET/ref['path']).open('rb') as f:f.seek(start);item=f.read(n)
    assert hashlib.sha256(item).hexdigest()==h
    return orjson.loads(zlib.decompress(item))
def task(stage,i,env,arm,g,other=None,trial=None):
    e=envs()[env];room=e['room'];elite=room=='Elite';b=base()
    data=b['elite'][g] if elite else groups()[g]
    if elite:assert data['id']==env and data['floor']==e['floor']
    uid=digest('unit',stage,i,env,arm,g,trial)[:20]
    search=int(digest('search',stage,i,env if trial==None else 'common')[:8],16)
    battle=None if trial==None else int(digest('future-combat',stage,i,trial)[:16],16)
    return dict(unit=uid,stage=stage,i=i,env=env,arm=arm,g=g,group=data['group'],other=other,room=room,enc=e['boss'],floor=e['floor'],
        search=search,battle=battle,trial=trial)
def expected(t):
    u=t['env'];e=envs()[u];a=t['arm'];elite=t['room']=='Elite'
    x=record(*e['loc']);assert x['id']==u==donor(x['seed']) and t['floor']==x['floor'] and t['enc']==x['encounter']
    q=dict(origin(x),seed=t['search'],battle=t['battle'],bare=a=='F')
    if a in ('A','A0','B'):
        who=t['other'] if a=='B' else u
        y=record(*envs()[who]['loc']);cs=get_cards(y['public']['deck'])
        h=sig(sorted(cs));h2=sig(cs);donors=[who];where=y['floor']-1
        if a=='B':assert u!=who and y['room']=='Boss';q.update(other=origin(y))
        q.update(mode={'A':'direct','A0':'self','B':'other'}[a])
    else:
        g=base()['elite'][t['g']] if elite else groups()[t['g']]
        assert t['group']==g['group']
        h,h2,gold,ids=g['arms'][CODES[a]]
        donors=g['donors'];where=g['where'] if elite else 30
        q.update(mode='codes',codes=ids)
    gap=verify_time(t['floor'],where)
    meta=dict(id=u,loc=e['loc'],h=h,h2=h2,donors=donors,where=where,gap=gap,key=sig(q),root=e['root'])
    return q,meta,x
def compare(t,q,m,x,z):
    assert 'failure' not in z,(t,z)
    e=envs()[t['env']];f=z['fields'];h=f['trace'];entry=z['entry'];o=z['opening'];a=t['arm']
    assert f['enc'][:2]==[t['enc'],t['room']] and f['floor']==entry['floor']==t['floor'] and f['act']==2
    assert h['before']==e['pre']['resource'] and h['move']==e['pre']['move']
    assert sig(sorted(f['cards']))==m['h'] and sig(f['cards'])==m['h2']
    assert h['len']==len(entry['deck'])==len(f['cards']) and h['first']+h['len']<=h['next']
    assert z['legal'] and o['enemies']
    if a=='F':
        v=h['effective']
        assert (v['hp'],v['max'],v['gold'],v['relics'],v['potions'],v['belt'])==(64,80,99,['BurningBlood'],[],2)
        assert v['counters']=='{}' and v['wax']=='{}' and v['melted']=='{}' and not v['slots']
    else:assert h['effective']==h['before']
    if a in ('A','A0'):
        assert z['entry']==x['public'] and o==x['opening'] and sig(z)==e['root']
    else:
        assert entry['instances']==[f'CardUid({i+1})' for i in range(h['len'])]
        if a=='B':assert entry['deck']==record(*envs()[t['other']]['loc'])['public']['deck']
    if t['trial']==None:assert h['cursor']==h['before']['cursor']
    else:
        assert h['cursor']==[0]*9 and h['after'][0]>0 and q['battle']==t['battle']
    return True
def validate(t,pre):
    q,m,x=expected(t);z=pre.ask(q)
    compare(t,q,m,x,z)
    return q,m,z
def plan(stage):
    if stage=='pilot':return load(read(Z/'pilot.json')['tasks'])
    return load(read(Z/(stage+'.json'))['tasks'])
def interleave(seq):
    return sorted(seq,key=lambda t:(t['i'],digest('interleave',t['unit'])))
def block_tasks(stage,i):
    b=base();pilot=stage=='pilot';es=b['pilot' if pilot else 'calibration'][i];other=b['B'][i if pilot else i+4]
    tasks=[]
    for u in es:
        for a in [*ARMS,*(['A0'] if pilot else []),*(['F'] if not pilot and i<32 else [])]:
            tasks.append(task(stage,i,u,a,i if pilot else 12+i,other if a=='B' else None))
    return tasks
def elite_tasks(stage,i):
    j=i+(0 if stage=='pilot' else 4);v=base()['elite'][j]
    return [task(stage,i,v['id'],a,j) for a in (['A','A0','C','E'] if stage=='pilot' else ['A','C','E'])]
